---
title: "Groups, broadcasts, and deployment"
description: "Select recipients, manage groups, and understand Realtime limits, cancellation, and per-worker scope."
editUrl: true
lastUpdated: false
---

Groups select connections belonging to one hub: chat participants, dashboard viewers, or clients following an operation. They are an in-memory recipient selection, not a permission system or persistent subscription.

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

    __slots__ = ()

    @remote
    async def announce(self, text: str) -> dict[str, int]:
        result = await self.clients.others.send(
            "announcement",
            {"text": text, "sender": self.context.connection_id},
        )
        return {"sent": result.sent, "failed": result.failed}
```

This operation notifies other users connected to `NotificationHub`. The sender receives only its `completion` acknowledgement, not the `announcement` event. Handle events as follows inside the client's WebSocket listener:

```javascript
function receiveAnnouncement(message) {
    if (message.type === "send" && message.target === "announcement") {
        const announcement = message.args[0];
        console.log(announcement.sender, announcement.text);
    }
}
```

Event names must be public Python identifiers of at most 128 characters: `announcement` is valid; names containing dots or `:` are not. Up to 64 arguments per event are supported, all serializable by the connection's codec.

Use `await self.clients.caller.invoke("method", *args, timeout=5.0)` or select one connection with `self.clients.client(id)` to await a value from its handler. The return value can be `None`. A selection built with `clients([id])` or `group(name)` raises `RuntimeError` on invocation, even if it contains exactly one connection.

Handle `ConnectionError` if the selected client is unavailable and `TimeoutError` if sending and waiting for the result exceeds the deadline in seconds. With `timeout=None`, the connection uses `REALTIME_CLIENT_RESULT_TIMEOUT`. A client that replies with an error raises `orionis.realtime.errors.ClientInvocationError`. See the [server-to-client exchange](/en/realtime/protocol-and-streaming).

## Join and leave groups

`await self.groups.join(name)` adds the current connection; repeated joins consume no additional slot. `await self.groups.leave(name)` removes it; repeated leaves are harmless. Names must remain nonempty after stripping whitespace and contain at most 256 characters; Orionis preserves the original name without normalizing it.

A public-room example, separate from the chat whose room is fixed by its URL:

```python
from orionis.realtime import Hub, remote
from orionis.realtime.errors import RPCError


class RoomHub(Hub):

    __slots__ = ()

    @remote
    async def join(self, room: str) -> None:
        if room not in {"lobby", "python-help"}:
            raise RPCError("unknown_room", "Unknown public room")
        await self.groups.join(room)

    @remote
    async def leave(self, room: str) -> None:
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

    async def announce(self, room: str, text: str) -> dict[str, int]:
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

    def __init__(self, manager: IConnectionManager) -> None:
        self.manager = manager

    async def send(self, room: str) -> int:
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
    def __init__(self, manager: IConnectionManager) -> None:
        self.manager = manager

    def counts(self, room: str) -> dict[str, int]:
        return {
            "hub": len(self.manager.connectionIds(ChatHub)),
            "room": len(self.manager.groupIds(ChatHub, room)),
        }
```

With two ready tabs in the same room, both counters are `2`. Check application permissions before exposing these details through an endpoint. `get(connection_id, hub=None)` returns a ready connection or `None`; supplying the hub limits its namespace. `snapshot()` includes all owned connections, even provisional ones. The native `ConnectionManager` also exposes `connectionCount` and `groupCount` properties: the first includes provisional and closing connections; the second counts nonempty hub/group entries. Custom implementations of `IConnectionManager` need not provide those two convenience properties.

## What a broadcast result means

`send(...)` returns `BroadcastResult` with two counters:

- `sent`: recipients whose transport write completed successfully.
- `failed`: recipients that were unavailable or failed delivery.

These are not read receipts or acknowledgements of JavaScript execution. With no recipients, both counters are zero. A connection closing during the broadcast can count as failed.

Selection snapshots identifiers and checks availability again before sending. Every recipient belongs to the namespace of a **hub class**. Registering the same class at two URLs shares its connections and groups; URL prefixes do not create separate namespaces.

## Limit configuration

`config/realtime.py` configures `RealtimeConfig`. The provider validates the configuration entity or mapping and registers an immutable instance.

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

Scalar calls use `invocation_timeout` when the client omits `timeout`. Streams have no default lifetime deadline: an explicit `invoke` timeout does set one, up to `invocation_timeout`. Larger values are rejected with `invalid_arguments`.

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

## Workers and deployment

The default `ConnectionManager` only knows connections in the current process/worker. Restarting loses connections, groups, and pending results; there are no offline messages, replay, or automatic client reconnection.

For a chat test with one registry, use the [single-worker command](/en/realtime/chat#4-run-with-one-worker) or the development server. Select the production worker count explicitly if your deployment requires every connection to share a registry.

Session affinity can keep a connection on its worker. Cross-worker delivery requires a shared backplane and a compatible `IConnectionManager` implementation. The native registry uses process memory even when other services use Redis.

### Implementing a connection manager

`register(connection)` tracks a connection instance. `unregister(connection)` removes that instance and its group memberships. The built-in manager ignores an absent or replaced instance on unregister. Recipients implement the `RealtimeConnectionLike` protocol, including `await sendEncoded(data)` for text or binary frames.

Import `RealtimeConnectionLike` and `IConnectionManager` from `orionis.realtime.contracts` when implementing a registry. The connection supplied by the runtime exposes these members:

| Member | Use in a registry or delivery adapter |
| --- | --- |
| `context`, `hub` | Use `context.connection_id` to identify the connection and the Hub class to scope group membership. |
| `ready`, `closing` | The built-in manager selects a connection for delivery once it is ready and while it is open. |
| `protocol`, `await sendEncoded(data)` | Choose the connection’s codec and await the write of its encoded `str` or `bytes` frame. |
| `await invoke(target, *args, timeout=None)` | Await one client's result, which can be `None`. The deadline is in seconds and defaults to the configured client-result timeout. |

When application code calls `await target.send(event, *args)`, the target delegates to `await manager.broadcast(hub, connection_ids, envelope)`. The contract takes the Hub class, a tuple of connection IDs and an envelope encodable by the selected clients’ codecs. It returns a `BroadcastResult` with `sent` and `failed` counts. Encoding can raise `TypeError` or `ValueError` before delivery. Cancellation propagates to the caller.

The native manager attempts each occurrence in the tuple and counts unavailable IDs as failures. An empty tuple returns zero for both counts. The application-level selector `clients(ids)` removes duplicate IDs before calling the manager.

The registry is designed for the application's event loop; it is not a global container supporting safe mutation from threads. For production, configure HTTPS/`wss:`, proxy upgrade support, and infrastructure deadlines suitable for long connections; Realtime options do not configure that proxy automatically.
