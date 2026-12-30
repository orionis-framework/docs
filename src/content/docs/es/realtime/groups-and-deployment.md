---
title: "Grupos, difusión y despliegue"
description: "Selecciona destinatarios, administra grupos y comprende los límites, la cancelación y el alcance por worker de Realtime."
editUrl: true
lastUpdated: false
---

Los grupos seleccionan conexiones de un hub, como participantes de un chat, espectadores de un tablero o clientes que siguen una operación. En Orionis, el manager nativo conserva las membresías en el worker actual. Autentica la conexión y autoriza el acceso a los recursos antes de incorporar miembros o publicar.

El [chat con salas](/es/realtime/chat) muestra un caso completo. Aquí se detallan las alternativas de selección y las condiciones de ejecución.

## Seleccionar destinatarios

Dentro de un método del hub, `self.clients` expone:

| Selección | Destinatarios |
|---|---|
| `self.clients.all` | Todas las conexiones listas del mismo hub. |
| `self.clients.caller` | Solo la conexión actual. |
| `self.clients.others` | Las demás conexiones listas del mismo hub. |
| `self.clients.client(connection_id)` | Un identificador concreto del mismo hub. |
| `self.clients.clients(connection_ids)` | Varios identificadores, sin duplicados. |
| `self.clients.group(name)` | Miembros listos de un grupo del mismo hub. |

`all`, `caller` y `others` son **propiedades**. `client(...)`, `clients(...)` y `group(...)` son **métodos**. En cualquier selección, `await target.send(event, *args)` envía un evento sin esperar una respuesta de aplicación del cliente.

Por ejemplo, guarda `app/realtime/notification_hub.py` y registra `Route.hub("/realtime/notifications", NotificationHub)`:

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

La operación notifica a las otras conexiones listas de `NotificationHub`. El emisor recibe el resultado del método en su `completion` correlacionada. Registra el handler en el [cliente de JavaScript o TypeScript](/es/realtime/javascript-client) antes de publicar.

```javascript
const unsubscribe = client.on("announcement", ([announcement]) => {
    console.log(announcement.sender, announcement.text);
});
```

El nombre del evento debe ser un identificador Python público de hasta 128 caracteres: `announcement` es válido; un nombre con puntos o `:` no lo es. Se admiten hasta 64 argumentos por evento, todos serializables por el codec de la conexión.

Conserva la función `unsubscribe` y ejecútala al abandonar la vista. `caller` y `client(id)` también admiten `await target.invoke("method", *args, timeout=...)` para esperar un resultado del cliente. Utiliza `send()` con `.clients([id])` y los demás selectores múltiples. El [protocolo](/es/realtime/protocol-and-streaming) explica ambas direcciones, la cancelación y los errores de callbacks.

Dentro de un hub, usa identificadores de destinatarios autorizados y solicita un resultado solo a un cliente conectado con un manejador registrado.

```python
async def notify_team(self, team_ids, leader_id):
    await self.clients.clients(team_ids).send("message", "Report ready")
    leader = self.clients.client(leader_id)
    return await leader.invoke("confirm", "Report ready", timeout=5)
```

## Incorporarse y salir de grupos

`await self.groups.join(name)` agrega la conexión actual; repetir la incorporación no consume otra plaza. `await self.groups.leave(name)` la retira; repetir la salida es inofensivo. El nombre debe ser una cadena no vacía tras quitar espacios, de hasta 256 caracteres; Orionis conserva el nombre original, sin normalizarlo.

Un ejemplo de salas públicas, distinto al chat cuya sala está fijada por la URL:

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

Registra `Route.hub("/realtime/rooms", RoomHub)`. El cliente debe esperar la `completion` de `join` antes de dar por efectiva la incorporación o iniciar una operación que dependa de ella; las invocaciones pueden ejecutarse concurrentemente.

Una sala privada necesita comprobar la identidad y el permiso sobre ese recurso **antes** de `join`. Aceptar cualquier nombre enviado por el cliente no demuestra autorización. También verifica permisos al publicar: pertenecer a un grupo no crea automáticamente una política de acceso.

Al desconectar, Orionis retira todas las membresías. Un grupo sin miembros desaparece. Al reconectar se obtiene un nuevo `connection_id` y deben reconstruirse las suscripciones de la aplicación.

## Difundir desde servicios de aplicación

Con el provider Realtime inicializado puedes enviar eventos desde código que no es un hub mediante la fachada pública:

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

Esta clase puede utilizarse desde un controlador o servicio que ya haya autorizado la operación. No expone por sí misma un endpoint público. Debe ejecutarse en el **mismo worker** que mantiene las conexiones. Un comando CLI, un worker de colas o un proceso separado normalmente tiene otro registro vacío.

La fachada utiliza el singleton `IConnectionManager` del contenedor. Como alternativa, inyecta el contrato en un servicio:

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

`Realtime.hub(HubClass)` y `manager.hub(HubClass)` ofrecen las mismas selecciones, pero no tienen llamador: `caller` y `others` requieren el contexto de una conexión y producen error fuera de él.

## Inspeccionar clientes conectados

`IConnectionManager.connectionIds(HubClass)` y `groupIds(HubClass, name)` devuelven sincrónicamente tuplas de IDs de conexiones listas y sin cierre en curso. Son instantáneas del worker actual, no listas persistentes de usuarios. Para un servicio interno que utiliza el hub del chat:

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

Con sólo dos pestañas listas en la misma sala, ambos contadores son `2`. Comprueba los permisos de aplicación antes de exponer estos datos mediante un endpoint. `get(connection_id, hub=None)` devuelve una conexión lista o `None`; pasar el hub limita su espacio de nombres. `snapshot()` incluye todas las conexiones registradas, incluso las provisionales. El `ConnectionManager` nativo también expone `connectionCount` y `groupCount`: el primero incluye conexiones provisionales y en cierre; el segundo cuenta entradas hub/grupo no vacías. Las implementaciones propias de `IConnectionManager` no están obligadas a proporcionar estas dos propiedades auxiliares.

En una prueba del registro, busca una conexión lista por hub. La instantánea también incluye entradas provisionales.

```python
def check_registry(manager, connection_id):
    ready = manager.get(connection_id, NotificationHub)
    assert ready is not None
    assert ready in manager.snapshot()
```

## Qué significa el resultado de difusión

`send(...)` devuelve `BroadcastResult` con dos contadores:

- `sent`: destinatarios cuya escritura al transporte terminó correctamente.
- `failed`: destinatarios que no estaban disponibles o cuya entrega falló.

Los contadores describen escrituras al transporte. La escritura completada por el servidor y la finalización del handler JavaScript del cliente son eventos distintos. Utiliza `invoke()` sobre un solo cliente cuando la operación necesite un resultado correlacionado de ese handler. Con una selección vacía, ambos contadores son cero. Enviar a un ID explícito no disponible cuenta como un fallo. La codificación para los destinatarios seleccionados ocurre antes de comenzar las entregas. Un error de codificación se propaga al llamador; un error al escribir en el transporte incrementa `failed`.

Cada difusión se dirige a los registros que estaban listos al inicio. El gestor vuelve a comprobar el registro original antes de escribir. Si se desconecta un socket y otro toma su ID, ese intento cuenta como `failed`. El reemplazo no recibe el mensaje anterior. Un ID seleccionado explícitamente que se conecta o queda listo durante la entrega también cuenta como fallo. Una difusión posterior puede alcanzar esas conexiones nuevas.

Cada destinatario pertenece al espacio de nombres de una **clase de hub**. Registrar la misma clase en dos URL comparte sus conexiones y grupos.

### Entregar directamente un mensaje del protocolo

El uso habitual en un hub es `self.clients.clients(connection_ids).send(...)`, que elimina identificadores duplicados. Si una integración ya tiene un mensaje compatible con los códecs de las conexiones, importa `Realtime` desde `orionis.support.facades` y llama a `await Realtime.broadcast(NotificationHub, ("a", "a"), envelope)`. Este método de bajo nivel intenta **cada aparición** en la tupla. Para una conexión `"a"` lista en `NotificationHub`, dos escrituras correctas producen `sent=2`. Un ID no disponible repetido dos veces produce `failed=2`. Para una tupla vacía ambos contadores son cero.

En una prueba de integración de bajo nivel, proporciona el identificador de una conexión lista y un evento válido.

```python
from orionis.support.facades import Realtime

async def notify(connection_id):
    envelope = {"type": "send", "target": "message", "args": ["Ready"]}
    return await Realtime.broadcast(NotificationHub, (connection_id,), envelope)
```

## Configuración de límites

La sección `realtime` ya proporciona un `RealtimeConfig` inmutable validado, incluidos los defaults del core respaldados por entorno. Usar un hub no requiere generar configuración. Si debes cambiar un presupuesto, modifica la fuente existente de la aplicación; solo cuando falta un archivo editable, `uv run orionis bootstrap:config realtime` es una ayuda opcional. Aplica los cambios deliberados mediante el flujo existente de reinicio/caché.

| Opción | Variable de entorno | Predeterminado |
|---|---|---|
| `max_message_size` | `REALTIME_MAX_MESSAGE_SIZE` | `1048576` bytes entrantes. |
| `max_concurrent_invocations` | `REALTIME_MAX_CONCURRENT_INVOCATIONS` | `16` por conexión. |
| `max_pending_client_invocations` | `REALTIME_MAX_PENDING_CLIENT_INVOCATIONS` | `32` resultados de cliente pendientes por conexión. |
| `invocation_timeout` | `REALTIME_INVOCATION_TIMEOUT` | `30.0` segundos por llamada ordinaria. |
| `client_result_timeout` | `REALTIME_CLIENT_RESULT_TIMEOUT` | `30.0` segundos para envío y resultado de `client.invoke`. |
| `broadcast_concurrency` | `REALTIME_BROADCAST_CONCURRENCY` | `32` entregas simultáneas por difusión. |
| `max_groups_per_connection` | `REALTIME_MAX_GROUPS_PER_CONNECTION` | `64` membresías por conexión. |

Los contadores deben ser enteros positivos, sin aceptar booleanos. Los plazos deben ser números finitos positivos. Ningún timeout de esta tabla limita la duración total de la conexión.

Un ejemplo de configuración por entorno:

```dotenv
REALTIME_MAX_MESSAGE_SIZE=1048576
REALTIME_MAX_CONCURRENT_INVOCATIONS=16
REALTIME_MAX_PENDING_CLIENT_INVOCATIONS=32
REALTIME_INVOCATION_TIMEOUT=30.0
REALTIME_CLIENT_RESULT_TIMEOUT=30.0
REALTIME_BROADCAST_CONCURRENCY=32
REALTIME_MAX_GROUPS_PER_CONNECTION=64
```

Las llamadas ordinarias utilizan `invocation_timeout` si el cliente omite `timeout`. Los streams declarados tienen duración ilimitada por defecto. Un `timeout` explícito en `invoke` limita el stream y debe respetar `invocation_timeout`; los valores superiores producen `invalid_arguments`. Un método con una anotación amplia de retorno mantiene el plazo ordinario hasta que el runtime reconoce el iterable asíncrono devuelto. Consulta [protocolo y streams](/es/realtime/protocol-and-streaming) para los flujos declarados y detectados dinámicamente. El presupuesto local `timeoutMs` del cliente JavaScript se configura por separado.

También se aplican los límites WebSocket de `config/http.py`: `WEBSOCKET_MAX_MESSAGE_SIZE` y `WEBSOCKET_MAX_CONNECTIONS`, además de la política de orígenes. Elevar el límite Realtime no eleva el del transporte. Consulta [WebSocket](/es/realtime/websocket) para las opciones y diferencias de los adaptadores.

## Concurrencia, cancelación y limpieza

```mermaid
flowchart TD
    A["invoke recibido"] --> B{"¿Hay capacidad por conexión?"}
    B -- No --> C["completion error: busy"]
    B -- Sí --> D["Tarea y scope propios"]
    D --> E["Ejecutar método o producir stream"]
    E --> F["Esperar escritura del socket"]
    F --> G["Liberar productor y scope"]
    G --> H["Enviar terminación si sigue abierta y liberar presupuesto"]
    E --> I["cancel, timeout o desconexión"]
    I --> J["Cancelar cooperativamente y cerrar iterador"]
    J --> G
```

Las escrituras de una conexión se serializan y esperan al transporte: un cliente lento ejerce backpressure. Un stream no avanza al siguiente elemento antes de entregar el anterior. Los broadcasts limitan el número de entregas concurrentes y reutilizan la codificación por codec.

Un fallo de escritura marca la conexión como cerrándose y cancela su tarea propietaria. Al desconectar se cancelan las invocaciones, se resuelven con error los resultados de cliente pendientes y se libera el trabajo propio antes de `onDisconnect()`.

El cierre de la aplicación cancela sus conexiones WebSocket y espera la limpieza cooperativa durante un plazo de cinco segundos. Usa `try/finally` para recursos abiertos por generadores o métodos; no ocultes `CancelledError` ni crees tareas que sobrevivan a la conexión sin gestionarlas explícitamente.

Registra la desconexión en el hub. El entorno de ejecución ya retiró la conexión de sus grupos.

```python
import logging
from orionis.realtime import Hub

class NotificationHub(Hub):
    async def onDisconnect(self, code: int, reason: str | None = None):
        logging.info("Closed %s (%s)", self.context.connection_id, code)
```

## Workers y despliegue

El `ConnectionManager` predeterminado mantiene las conexiones y los grupos del proceso actual. Reiniciar elimina los registros, las membresías y las llamadas pendientes. Las aplicaciones que necesitan conservar o reproducir mensajes deben gestionar su almacenamiento y recuperación. `RealtimeClient` puede reconectar el transporte automáticamente según su política de reconexión. Tras reconectar, vuelve a incorporar los grupos autorizados y restaura las suscripciones de la aplicación. Las llamadas y los streams interrumpidos terminan con error. Decide qué operaciones puedes repetir de forma segura.

Utiliza la topología real de workers de la aplicación. Un lanzador de desarrollo existente suele tener uno; en producción se utiliza uno en Windows y una cantidad basada en CPU en Unix. La [comprobación opcional del chat](/es/realtime/chat#4-ejecutar-con-un-solo-worker) necesita participantes en el mismo proceso con el registro en memoria. No cambies APP_ENV ni inicies otro servidor para hacer que esa comprobación pase.

Una afinidad de sesión puede mantener una conexión en su worker, pero no permite por sí misma difundir a conexiones de otros workers. Al implementar `IConnectionManager`, `register(connection)` registra la instancia de conexión y `unregister(connection)` elimina esa instancia y sus pertenencias a grupos. El gestor integrado ignora una instancia ausente o reemplazada durante la baja. El protocolo `RealtimeConnectionLike` requiere que los destinatarios implementen `await sendEncoded(data)` para tramas de texto o binarias. Para distribución necesitas un backplane propio y una implementación compatible de `IConnectionManager`, junto con las garantías de entrega que tu aplicación requiera. El framework no activa Redis pub/sub por configurar Redis en otro módulo.

El registro está pensado para el event loop de la aplicación; no es un contenedor global seguro para mutaciones desde hilos. Para producción configura HTTPS/`wss:`, soporte de upgrade en el proxy y plazos de infraestructura adecuados a conexiones largas; las opciones Realtime no configuran automáticamente ese proxy.

Usa un gestor de pruebas y una conexión JSON de prueba. Retira siempre la misma instancia que registraste.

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

### Cierre de Node.js nativo en Windows

Prueba las llamadas, los callbacks, la cancelación de streams y la reconexión con la interfaz de Granian que elegiste (ASGI o RSGI) antes de desplegar.

Cuando compruebes tu entorno, ejecuta `await client.dispose()` en `finally` y verifica que el proceso Node.js termine al finalizar todas las tareas. El estado `disposed` describe solo esa instancia del cliente.

En un módulo ES de Node.js, libera el cliente incluso si falla la conexión. Pasa la URL WebSocket como primer argumento.

```javascript
import { RealtimeClient } from "@orionis-framework/realtime-client";

const client = new RealtimeClient(process.argv[2]);
try {
    await client.connect();
} finally {
    await client.dispose();
}
```
