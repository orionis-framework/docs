---
title: "Chat con salas en Realtime"
description: "Construye un chat completo con un Hub tipado, salas aisladas, una vista HTML y JavaScript nativo."
editUrl: true
lastUpdated: false
---

Este ejemplo conecta varias pestañas a una sala pública, valida mensajes y los difunde a sus participantes. Utiliza Orionis Framework, `Hub`, schemas de Orionis y el [cliente de JavaScript y TypeScript](/es/realtime/javascript-client).

Es una demostración **anónima**: el nombre lo proporciona el usuario y cualquier persona que conozca la URL puede entrar. Una aplicación privada debe resolver la identidad y autorizar la sala antes de incorporarla al grupo. Aquí no se guarda historial ni se promete entrega a usuarios desconectados.

## 1. Crear el hub

Añade las operaciones del chat a un hub adecuado de la aplicación o crea el módulo de ejemplo siguiente si la ruta está libre. El generador es una forma opcional de crear una clase faltante; omítelo al integrar un hub existente.

```bash
uv run orionis make:realtime-hub chat
```

En un módulo de ejemplo recién generado y aún sin uso, implementa la clase siguiente en lugar de su acción echo inicial. Si ese módulo o hub ya atiende operaciones de la aplicación, consérvalas e integra `ChatMessage`, `onConnect()` y `publish()` de forma deliberada, o elige otra clase/módulo y ajusta el import de su ruta.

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

La sala proviene de la URL del handshake, no del mensaje enviado por el cliente. `onConnect()` incorpora la conexión al grupo antes de anunciar `ready`. `publish()` valida el schema, rechaza texto compuesto únicamente por espacios y difunde el evento `message` a los miembros de esa sala, incluido el emisor.

El valor devuelto es una **confirmación de entregas al transporte**. No confirma que cada navegador haya mostrado el mensaje. El mensaje visible llega por el evento `send`, por lo que el cliente no lo añade otra vez al recibir `completion`.

## 2. Registrar el socket y la página

Añade esta declaración al archivo WebSocket registrado por la aplicación. La URL del chat necesita `room`; conserva un endpoint `/realtime/echo` existente si la aplicación lo utiliza. Son rutas distintas, no un motivo para reemplazar el registro de un hub operativo.

```python
from app.realtime.hubs.chat_hub import ChatHub
from orionis.support.facades import Route

Route.hub("/realtime/chat/{room:slug}", ChatHub).name("realtime.chat")
```

`slug` admite letras ASCII minúsculas, dígitos y guiones. Por ejemplo, `lobby` o `python-help`. Una sala que no coincida con el convertidor no resuelve la ruta.

En `routes/web.py` añade la página HTML:

```python
from orionis.support.facades import Route

Route.view("/chat", "chat").name("chat")
```

Comprueba que la llamada existente a `app.withRouting(...)` incluya `web="routes/web.py"` y `websocket="routes/websocket.py"` antes de `app.create()`. Conserva las demás rutas. [Rutas y ciclo de vida](/es/realtime/routing-and-lifecycle) detalla esta configuración.

Incluye una sola vez el archivo de WebSocket en el registro actual de bootstrap/app.py. Conserva tus demás archivos de rutas.

```python
app.withRouting(
    web="routes/web.py",
    api="routes/api.py",
    websocket="routes/websocket.py",
)
app.create()
```

## 3. Crear el cliente del navegador

Si tu frontend aún no incluye el cliente, [instala el cliente más reciente desde npm](/es/realtime/javascript-client#instalar-desde-npm). Esta página HTML utiliza módulos nativos del navegador. Sigue la sección [Servir el módulo desde Orionis](/es/realtime/javascript-client#servir-el-módulo-desde-orionis) para exponer el archivo instalado `orionis-realtime.js` en `/assets/orionis-realtime.js`.

Si tu frontend usa un empaquetador, importa `RealtimeClient` desde `@orionis-framework/realtime-client`. En un proyecto TypeScript puedes [tipar el método `publish` y el evento `message`](/es/realtime/javascript-client#usar-typescript) en archivos `.ts` y `.tsx`.

Guarda este documento completo en `resources/views/chat.html`, el directorio predeterminado de vistas:

```html
<!doctype html>
<html lang="es">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Orionis Realtime Chat</title>
</head>
<body>
    <h1>Chat: <span id="room"></span></h1>
    <p id="status" role="status">Conectando...</p>
    <form id="chat-form">
        <label>
            Nombre
            <input id="author" maxlength="40" value="Ada" required>
        </label>
        <label>
            Mensaje
            <input id="text" maxlength="500" required>
        </label>
        <button id="send" disabled>Enviar</button>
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
            validation_error: "Nombre o mensaje inválido.",
            empty_message: "Escribe un nombre y un mensaje.",
            busy: "Hay demasiadas operaciones; intenta nuevamente.",
            timeout: "El servidor no completó la operación a tiempo.",
        };

        function updateButton() {
            button.disabled = sending || client.state !== "connected";
        }

        client.onState(({ state }) => {
            status.textContent = state === "connected"
                ? "Conectado a " + room
                : "Estado: " + state;
            updateButton();
        });
        client.onError((error) => {
            delivery.textContent = errorText[error.code] || "Realtime informó de un problema.";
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
                status.textContent = "Utiliza una sala de 1–256 letras minúsculas, dígitos o guiones.";
                return;
            }
            try {
                await client.connect();
            } catch {
                status.textContent = "Conexión no disponible.";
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
                delivery.textContent = "Entregas: " + result.delivered
                    + "; fallos: " + result.failed + ".";
                if (text.value === sentText) text.value = "";
                text.focus();
            } catch (error) {
                delivery.textContent = errorText[error.code] || "No se pudo confirmar la entrega. El mensaje no se reenviará automáticamente.";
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

El cliente valida la sala según los caracteres de la ruta y el presupuesto de grupos de 256 caracteres antes de conectar. Espera `ready` antes de habilitar el envío y se reconecta según su política. Los cambios de estado controlan el estado de conexión. El observador `onError` también atiende fallos de callbacks y capacidad que pueden ocurrir con la conexión activa.

El plazo local es de ocho segundos y la operación del servidor solicita cinco. El texto sin confirmar permanece en el input para reconciliar una operación interrumpida. La lista visible conserva los últimos 200 mensajes para acotar el DOM. `pagehide` detiene el cliente y `pageshow` lo conecta de nuevo si la página vuelve desde la caché del navegador.

`textContent` muestra los mensajes como texto y evita interpretar contenido de usuarios como HTML. La conexión usa el mismo host y puerto que la página y selecciona `wss:` cuando se sirve por HTTPS.

<a id="4-ejecutar-con-un-solo-worker"></a>

## 4. Comprobar la entrega en el worker existente

Utiliza la página de chat de la aplicación y su origen HTTP actual. Para la comprobación opcional en dos pestañas, confirma primero que ambas conexiones llegan al mismo worker: el registro de salas integrado es local al proceso. Este ejemplo no requiere cambiar `APP_ENV`, iniciar otro servicio ni reemplazar ajustes del despliegue.


El servidor de desarrollo suele tener un worker y un despliegue puede tener varios. Interpreta los conteos de entrega dentro del worker de cada conexión. Si haces pruebas con Node.js, consulta las [recomendaciones para cerrar las conexiones](/es/realtime/groups-and-deployment#node-rsgi-shutdown).

El modo producción puede utilizar varios workers en Unix. `serve` deriva esa cantidad del entorno y la plataforma. Configura el lanzador de producción para un solo proceso cuando dependas de este registro local o implementa una estrategia distribuida. Consulta [Grupos y despliegue](/es/realtime/groups-and-deployment) antes de utilizar varios workers.

En el origen actual de la aplicación, abre opcionalmente dos pestañas en `/chat?room=lobby`, asigna nombres distintos y envía mensajes. Ambas reciben eventos de `lobby` si comparten worker. Una tercera pestaña en `/chat?room=python-help` solo recibe eventos de `python-help`. Conserva el prefijo de despliegue en las tres URLs.

Mantén el mismo host en las pestañas. El servidor comprueba el origen del handshake y la configuración predeterminada permite el mismo origen.

## Flujo de un mensaje

```mermaid
sequenceDiagram
    participant A as Navegador A
    participant K as Kernel WebSocket
    participant H as ChatHub
    participant B as Navegador B de la misma sala
    A->>K: Handshake /realtime/chat/lobby
    K->>H: onConnect() y groups.join("lobby")
    H-->>A: ready
    Note over B: B también se conecta y recibe ready
    A->>H: invoke publish con id y ChatMessage
    H->>H: Convertir y validar schema
    H->>A: send message
    H->>B: send message
    H-->>A: completion con delivered y failed
    A->>A: Resolver promesa sin duplicar mensaje
```

Las conexiones de otra sala no son destinatarias. El grupo se selecciona por clase de hub y nombre: si reutilizas `ChatHub` en otra ruta, la misma sala pertenece al mismo namespace. Un prefijo de URL por sí solo no aísla organizaciones o usuarios.

## Comprobar y ampliar el ejemplo

- Un mensaje válido aparece una vez en cada pestaña de la sala.
- La página recorta autor y texto antes del envío. Los valores vacíos, tipos inválidos o longitudes fuera del schema producen `validation_error`. Un RPC directo con cadenas compuestas solo por espacios alcanza la comprobación `empty_message` del hub.
- Al cerrar una pestaña, Orionis cancela sus llamadas pendientes y retira sus grupos.
- Al recargar se crea otra conexión, se ejecuta `onConnect()` y vuelve a unirse a la sala. No hay recuperación de mensajes anteriores.
- Si solo el emisor recibe mensajes entre distintas pestañas, comprueba que el servidor use un worker y que todas compartan sala y host.

Para añadir historial, guarda mensajes en un servicio de dominio y consulta ese historial explícitamente. Para salas privadas, verifica permisos en la admisión y las operaciones. Para difusión desde otro proceso necesitas una estrategia distribuida; configurar Redis en otro módulo no transforma automáticamente este registro local en un backplane.
