---
title: "Groups, broadcasts, and deployment"
description: "Select recipients, manage groups, and understand Realtime limits, cancellation, and per-worker scope."
editUrl: true
lastUpdated: false
---

Groups select connections belonging to one hub, such as chat participants, dashboard viewers, or clients following an operation. In Orionis, the built-in manager stores this membership in the current worker. Authenticate the connection and authorize access to application resources before joining or publishing.

The [chat with rooms](/en/realtime/chat) provides a complete example. This chapter covers targeting alternatives and execution conditions.

## Select recipients

Inside a hub method, `self.clients` exposes:

| Selection | Recipients |
|---|---|
| `self.clients.all` | All ready connections in the same hub. |
| `self.clients.caller` | Only the current connection. |
| `self.clients.others` | Other ready connections in the same hub. |
| `self.clients.client(connection_id)` | One identifier in the same hub. |
| `self.clients.clients(connection_ids)` | Multiple identifiers, without duplicates. |
| `self.clients.group(name)` | Ready members of a group in the same hub. |

`all`, `caller`, and `others` are **properties**. `client(...)`, `clients(...)`, and `group(...)` are **methods**. Every selection supports `await target.send(event, *args)` to send an event without awaiting an application-level client response.

For example, save `app/realtime/notification_hub.py` and register `Route.hub("/realtime/notifications", NotificationHub)`:

```python
from orionis.realtime import Hub, remote


class NotificationHub(Hub):
    """Publish announcements to other connections of this hub."""

    @remote
    async def announce(self, text: str) -> dict[str, int]:
        """Send an announcement and return transport delivery counts.

        Parameters
        ----------
        text : str
            Announcement supplied by the caller.

        Returns
        -------
        dict[str, int]
            Successful and failed recipient writes.
        """
        result = await self.clients.others.send(
            "announcement",
            {"text": text, "sender": self.context.connection_id},
        )
        return {"sent": result.sent, "failed": result.failed}
```

This operation notifies other ready connections to `NotificationHub`. The sender receives the method's result in its correlated `completion`. Register the event handler on the [JavaScript or TypeScript client](/en/realtime/javascript-client) before publishing.

```javascript
const unsubscribe = client.on("announcement", ([announcement]) => {
    console.log(announcement.sender, announcement.text);
});
```

Event names must be public Python identifiers of at most 128 characters: `announcement` is valid; names containing dots or `:` are not. Up to 64 arguments per event are supported, all serializable by the connection's codec.

Keep the returned `unsubscribe` function and call it when leaving the view. `caller` and `client(id)` also support `await target.invoke("method", *args, timeout=...)` to await a client result. Use `send()` for `.clients([id])` and other multiple-recipient selectors. The [protocol](/en/realtime/protocol-and-streaming) shows both directions, cancellation, and callback failures.

Inside a hub, use trusted recipient IDs and request a result only from one connected client with a registered handler.

```python
async def notify_team(self, team_ids, leader_id):
    await self.clients.clients(team_ids).send("message", "Report ready")
    leader = self.clients.client(leader_id)
    return await leader.invoke("confirm", "Report ready", timeout=5)
```

## Join and leave groups

`await self.groups.join(name)` adds the current connection; repeated joins consume no additional slot. `await self.groups.leave(name)` removes it; repeated leaves are harmless. Names must remain nonempty after stripping whitespace and contain at most 256 characters; Orionis preserves the original name without normalizing it.

A public-room example, separate from the chat whose room is fixed by its URL:

```python
from orionis.realtime import Hub, remote
from orionis.realtime.errors import RPCError


class RoomHub(Hub):
    """Manage membership in two demonstration public rooms."""

    @remote
    async def join(self, room: str) -> None:
        """Join an allowed public room.

        Parameters
        ----------
        room : str
            Public room selected by the caller.

        Returns
        -------
        None
            Add the current connection idempotently.

        Raises
        ------
        RPCError
            If the requested public room is unavailable.
        """
        if room not in {"lobby", "python-help"}:
            raise RPCError("unknown_room", "Unknown public room")
        await self.groups.join(room)

    @remote
    async def leave(self, room: str) -> None:
        """Remove the current connection from a room.

        Parameters
        ----------
        room : str
            Membership to remove.

        Returns
        -------
        None
            Remove membership if present.
        """
        await self.groups.leave(room)
```

Register `Route.hub("/realtime/rooms", RoomHub)`. The client must await the `join` completion before treating membership as established or starting an operation that depends on it; invocations can run concurrently.

Private rooms need identity and resource permission checks **before** `join`. Accepting an arbitrary client-supplied name does not establish authorization. Check permissions when publishing too: group membership does not automatically create an access policy.

Disconnecting removes every membership. Empty groups disappear. Reconnecting obtains a new `connection_id` and application subscriptions must be reconstructed.

## Broadcast from application services

Once the Realtime provider is initialized, send events outside a hub through the public facade:

```python
from app.realtime.hubs.chat_hub import ChatHub
from orionis.support.facades import Realtime


class RoomNotifier:
    """Publish application notifications through the current worker."""

    async def announce(self, room: str, text: str) -> dict[str, int]:
        """Notify the authorized room and return delivery counts.

        Parameters
        ----------
        room : str
            Authorized destination room.
        text : str
            Message to publish.

        Returns
        -------
        dict[str, int]
            Successful and failed recipient writes.
        """
        result = await Realtime.hub(ChatHub).group(room).send(
            "message",
            {
                "room": room,
                "author": "System",
                "text": text,
                "sender": "system",
            },
        )
        return {"sent": result.sent, "failed": result.failed}
```

This class can be used from a controller or service that has already authorized the operation. It does not expose a public endpoint by itself. It must execute in the **same worker** that owns the connections. A CLI command, queue worker, or separate process normally has another empty registry.

The facade uses the container's `IConnectionManager` singleton. Alternatively, inject the contract into a service:

```python
from app.realtime.hubs.chat_hub import ChatHub
from orionis.realtime.contracts.manager import IConnectionManager


class RoomRefresh:
    """Send room refresh events through an injected manager."""

    def __init__(self, manager: IConnectionManager) -> None:
        """Store the application-owned connection manager.

        Parameters
        ----------
        manager : IConnectionManager
            Registry supplied by the container.

        Returns
        -------
        None
            Retain the manager for later broadcasts.
        """
        self.manager = manager

    async def send(self, room: str) -> int:
        """Publish a refresh event to the selected room.

        Parameters
        ----------
        room : str
            Authorized destination room.

        Returns
        -------
        int
            Number of successful transport writes.
        """
        result = await self.manager.hub(ChatHub).group(room).send("refresh")
        return result.sent
```

`Realtime.hub(HubClass)` and `manager.hub(HubClass)` provide the same selections but have no caller: `caller` and `others` need a connection context and raise errors outside one.

## Inspect connected clients

`IConnectionManager.connectionIds(HubClass)` and `groupIds(HubClass, name)` synchronously return tuples of ready, nonclosing connection IDs. They are snapshots in the current worker, not durable user lists. For an internal service using the chat hub:

```python
from app.realtime.hubs.chat_hub import ChatHub
from orionis.realtime.contracts.manager import IConnectionManager


class RoomPresence:
    """Inspect ready recipients in the current worker."""

    def __init__(self, manager: IConnectionManager) -> None:
        """Store the application-owned connection manager.

        Parameters
        ----------
        manager : IConnectionManager
            Registry supplied by the container.

        Returns
        -------
        None
            Retain the registry for presence snapshots.
        """
        self.manager = manager

    def counts(self, room: str) -> dict[str, int]:
        """Count ready connections in the hub and selected room.

        Parameters
        ----------
        room : str
            Room whose ready members are counted.

        Returns
        -------
        dict[str, int]
            Current hub and room recipient counts.
        """
        return {
            "hub": len(self.manager.connectionIds(ChatHub)),
            "room": len(self.manager.groupIds(ChatHub, room)),
        }
```

With only two ready tabs in the same room, both counters are `2`. Check application permissions before exposing these details through an endpoint. `get(connection_id, hub=None)` returns a ready connection or `None`; supplying the hub limits its namespace. `snapshot()` includes all owned connections, even provisional ones. The native `ConnectionManager` also exposes `connectionCount` and `groupCount` properties: the first includes provisional and closing connections; the second counts nonempty hub/group entries. Custom implementations of `IConnectionManager` need not provide those two convenience properties.

In a registry test, look up a ready connection by hub. The snapshot also includes provisional entries.

```python
def check_registry(manager, connection_id):
    ready = manager.get(connection_id, NotificationHub)
    assert ready is not None
    assert ready in manager.snapshot()
```

## What a broadcast result means

`send(...)` returns `BroadcastResult` with two counters:

- `sent`: recipients whose transport write completed successfully.
- `failed`: recipients that were unavailable or failed delivery.

These counters describe transport writes. The server's completed write and completion of the client's JavaScript handler are separate events. Use a single-client `invoke()` when the operation needs a correlated result from that handler. With an empty selection, both counters are zero. Sending to an explicit unavailable ID counts as one failure. Encoding a payload for the selected recipients happens before delivery begins. Encoding failures propagate to the caller; a transport write failure contributes to `failed`.

Each broadcast targets the registrations that were ready at its start. The manager checks the original registration again before writing. If a socket disconnects and another takes its ID, that attempt counts as `failed`. The replacement receives no earlier message. An explicitly selected ID that only connects or becomes ready during delivery also counts as failed. A later broadcast can reach those new connections.

Each recipient belongs to the namespace of a **hub class**. Registering the same class at two URLs shares its connections and groups.

### Deliver a protocol envelope directly

Most hub code uses `self.clients.clients(connection_ids).send(...)`, which removes duplicate identifiers. If an integration already has an envelope accepted by the connection codecs, import `Realtime` from `orionis.support.facades` and call `await Realtime.broadcast(NotificationHub, ("a", "a"), envelope)`. This lower-level method attempts **each occurrence** in the tuple. For a ready connection `"a"` in `NotificationHub`, two successful writes produce `sent=2`. An unavailable ID repeated twice produces `failed=2`. Both counters are zero for an empty tuple.

For a low-level integration test, supply a ready connection ID and a valid event envelope.

```python
from orionis.support.facades import Realtime

async def notify(connection_id):
    envelope = {"type": "send", "target": "message", "args": ["Ready"]}
    return await Realtime.broadcast(NotificationHub, (connection_id,), envelope)
```

## Limit configuration

The `realtime` section already supplies a validated immutable `RealtimeConfig`, including environment-backed core defaults. Normal hub usage requires no configuration file generation. If a budget must change, modify the application's existing source; only when an editable file is missing is `uv run orionis bootstrap:config realtime` an optional template helper. Apply deliberate changes through the existing restart/cache workflow.

| Option | Environment variable | Default |
|---|---|---|
| `max_message_size` | `REALTIME_MAX_MESSAGE_SIZE` | `1048576` incoming bytes. |
| `max_concurrent_invocations` | `REALTIME_MAX_CONCURRENT_INVOCATIONS` | `16` per connection. |
| `max_pending_client_invocations` | `REALTIME_MAX_PENDING_CLIENT_INVOCATIONS` | `32` pending client results per connection. |
| `invocation_timeout` | `REALTIME_INVOCATION_TIMEOUT` | `30.0` seconds per ordinary call. |
| `client_result_timeout` | `REALTIME_CLIENT_RESULT_TIMEOUT` | `30.0` seconds for `client.invoke` send and result. |
| `broadcast_concurrency` | `REALTIME_BROADCAST_CONCURRENCY` | `32` simultaneous deliveries per broadcast. |
| `max_groups_per_connection` | `REALTIME_MAX_GROUPS_PER_CONNECTION` | `64` memberships per connection. |

Counts must be positive integers, excluding booleans. Deadlines must be finite positive numbers. None of these timeouts limits the total connection lifetime.

An environment configuration example:

```dotenv
REALTIME_MAX_MESSAGE_SIZE=1048576
REALTIME_MAX_CONCURRENT_INVOCATIONS=16
REALTIME_MAX_PENDING_CLIENT_INVOCATIONS=32
REALTIME_INVOCATION_TIMEOUT=30.0
REALTIME_CLIENT_RESULT_TIMEOUT=30.0
REALTIME_BROADCAST_CONCURRENCY=32
REALTIME_MAX_GROUPS_PER_CONNECTION=64
```

Ordinary calls use `invocation_timeout` when the client omits `timeout`. Declared streams have an unlimited default lifetime. An explicit `invoke` timeout bounds the stream and must fit within `invocation_timeout`; larger values produce `invalid_arguments`. A method with a broad return annotation retains its ordinary deadline until the runtime recognizes the returned asynchronous iterable. See [protocol and streams](/en/realtime/protocol-and-streaming) for declared and dynamically detected streams. The JavaScript client's local `timeoutMs` budget is configured separately.

WebSocket limits from `config/http.py` also apply: `WEBSOCKET_MAX_MESSAGE_SIZE` and `WEBSOCKET_MAX_CONNECTIONS`, plus the origin policy. Raising the Realtime limit does not raise the transport limit. See [WebSocket](/en/realtime/websocket) for options and adapter differences.

## Concurrency, cancellation, and cleanup

```mermaid
flowchart TD
    A["invoke received"] --> B{"Connection capacity available?"}
    B -- No --> C["completion error: busy"]
    B -- Yes --> D["Owned task and scope"]
    D --> E["Execute method or produce stream"]
    E --> F["Await socket write"]
    F --> G["Release producer and scope"]
    G --> H["Send termination if still open and release budget"]
    E --> I["cancel, timeout, or disconnect"]
    I --> J["Cooperative cancellation and iterator closure"]
    J --> G
```

Writes on a connection are serialized and await the transport: a slow client applies backpressure. A stream does not advance to the next item before delivering the previous one. Broadcasts bound concurrent deliveries and reuse encoding per codec.

A write failure marks the connection as closing and cancels its owner task. Disconnecting cancels invocations, fails pending client results, and releases owned work before `onDisconnect()`.

Application shutdown cancels its WebSocket connections and waits up to five seconds for cooperative cleanup. Use `try/finally` for resources opened by generators or methods; do not swallow `CancelledError` or create tasks that outlive a connection without managing them explicitly.

Log disconnection in the hub. The runtime already removed the connection from its groups.

```python
import logging
from orionis.realtime import Hub

class NotificationHub(Hub):
    async def onDisconnect(self, code: int, reason: str | None = None):
        logging.info("Closed %s (%s)", self.context.connection_id, code)
```

## Workers and deployment

The default `ConnectionManager` tracks the current process's connections and groups. Restarting drops live registrations, memberships, and pending calls. Applications that need durable messages or replay must provide that storage and recovery workflow. `RealtimeClient` can reconnect its transport automatically according to its configured policy. After reconnecting, rejoin authorized groups and restore application subscriptions. Interrupted calls and streams end with an error. Decide which operations you can safely repeat.

Use the application's actual worker topology. An existing development launcher normally has one worker; production launchers use one on Windows and a CPU-based count on Unix. The [optional chat check](/en/realtime/chat#4-run-with-one-worker) needs its participants on the same process when using the in-memory registry. Do not change APP_ENV or launch another server merely to make that check pass.

Session affinity can keep a connection on its worker, but does not itself broadcast to other workers' connections. When implementing `IConnectionManager`, `register(connection)` tracks the connection instance and `unregister(connection)` removes that instance and its group memberships. The built-in manager ignores an absent or replaced instance on unregister. The `RealtimeConnectionLike` protocol requires recipients to implement `await sendEncoded(data)` for text or binary frames. Distribution requires your own backplane and a compatible `IConnectionManager` implementation, plus the delivery guarantees your application needs. The framework does not activate Redis pub/sub merely because Redis is configured in another module.

The registry is designed for the application's event loop; it is not a global container supporting safe mutation from threads. For production, configure HTTPS/`wss:`, proxy upgrade support, and infrastructure deadlines suitable for long connections; Realtime options do not configure that proxy automatically.

Use a dedicated test manager and a JSON connection fixture. Always remove the same instance that you registered.

```python
from orionis.realtime import HubProtocol

async def check_delivery(manager, connection):
    manager.register(connection)
    try:
        payload = {"type": "send", "target": "message", "args": ["Ready"]}
        await connection.sendEncoded(HubProtocol("json").encode(payload))
    finally:
        manager.unregister(connection)
```

<a id="node-rsgi-shutdown"></a>

### Native Node.js shutdown on Windows

Test calls, callbacks, stream cancellation and reconnection with your chosen Granian interface (ASGI or RSGI) before deploying.

When checking your own combination, await `client.dispose()` in `finally` and confirm that the Node.js process exits after all work finishes. The client's `disposed` state describes that instance alone.

In a Node.js ES module, dispose of the client even if the handshake fails. Pass the WebSocket URL as the first argument.

```javascript
import { RealtimeClient } from "@orionis-framework/realtime-client";

const client = new RealtimeClient(process.argv[2]);
try {
    await client.connect();
} finally {
    await client.dispose();
}
```
