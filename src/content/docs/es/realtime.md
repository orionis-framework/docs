---
title: "Realtime, WebSocket y SSE"
description: "Elige entre hubs Realtime, conexiones WebSocket y eventos SSE, comprende sus diferencias y sigue ejemplos completos de Orionis y JavaScript."
editUrl: true
lastUpdated: false
---

Orionis permite mantener conexiones para recibir mensajes de un chat, actualizar un panel o mostrar el avance de una operación. Puedes utilizar hubs Realtime, handlers WebSocket o respuestas SSE según el intercambio que necesite la aplicación. El [cliente oficial de JavaScript y TypeScript](/es/realtime/javascript-client) implementa el protocolo Realtime v1 con JSON.

Esta sección amplía tu aplicación Orionis existente. Trabaja desde su raíz y conserva su configuración y sus registros de bootstrap. Los ejemplos indican qué archivos crear, cómo registrar sus rutas, qué ejecutar en Python y cómo conectarse desde el navegador.

## Elegir el flujo adecuado

| Variante | Qué intercambias | Cuándo utilizarla |
| --- | --- | --- |
| **Realtime** | Invocaciones de métodos tipados, resultados, eventos y secuencias sobre WebSocket. | Chats con salas, notificaciones a grupos y operaciones que necesitan una respuesta correlacionada. |
| **WebSocket** | Mensajes de texto o binarios cuyo significado define tu aplicación. | Un protocolo propio o una conexión bidireccional sin el contrato de hubs. |
| **SSE** | Eventos de texto enviados por el servidor dentro de una respuesta HTTP abierta. | Progreso de trabajos, feeds y paneles donde el navegador principalmente recibe actualizaciones. |

**Realtime utiliza WebSocket como transporte.** Un `Hub` añade nombres de métodos, validación de argumentos, IDs de invocación y selección de destinatarios. Un WebSocket sencillo no interpreta automáticamente esos mensajes.

**SSE utiliza HTTP.** El navegador abre una petición GET con `EventSource` y recibe eventos. Para enviar una orden al servidor puedes utilizar otra petición HTTP; el canal SSE no se convierte por ello en bidireccional.

Mantén el flujo HTTP en routes/api.py. Registra las dos alternativas bidireccionales en routes/websocket.py con los manejadores de tu aplicación.

```python
from orionis.support.facades import Route

# routes/api.py
Route.get("/progress", progress)

# routes/websocket.py
Route.websocket("/live", live_socket)
Route.hub("/updates", UpdatesHub)
```

### Streaming HTTP y streams Realtime

La palabra *stream* aparece en varios contextos:

- `StreamingResponse` entrega fragmentos de bytes en una respuesta HTTP, por ejemplo un CSV.
- `EventStreamResponse` entrega eventos en el formato SSE, con campos como `event`, `data` e `id`.
- Un método Realtime que devuelve una secuencia asíncrona produce mensajes `stream_item` y `stream_complete` dentro del protocolo del Hub.

El cliente debe interpretar el formato de su canal. `EventSource` no consume un stream Realtime, y un objeto `WebSocket` no interpreta SSE.

## De la ruta al navegador

```mermaid
flowchart TD
    accTitle: Conexiones Realtime, WebSocket y HTTP en Orionis
    accDescr: La aplicación registra handlers WebSocket y hubs Realtime sobre WebSocket, además de rutas HTTP con respuestas SSE o streams de bytes. Cada cliente consume el formato de su endpoint.
    A["Aplicación Orionis y rutas registradas"] --> B["Conexión WebSocket"]
    A --> C["Petición HTTP GET"]
    B --> D["Route.websocket: handler de conexión"]
    B --> E["Route.hub: runtime de un Hub"]
    D <--> F["JavaScript: WebSocket y mensajes propios"]
    E <--> G["JavaScript: WebSocket y protocolo Realtime"]
    C --> H["Controlador devuelve EventStreamResponse"]
    H --> I["JavaScript: EventSource recibe eventos SSE"]
    C --> J["Controlador devuelve StreamingResponse"]
    J --> K["JavaScript: fetch consume bytes"]
```

Selecciona el flujo al registrar la ruta y construir el cliente. El cliente oficial Realtime utiliza las rutas de hub con JSON; un cliente MessagePack debe implementar las tramas binarias de ese protocolo. Consulta [protocolo y streams](/es/realtime/protocol-and-streaming) para la correspondencia entre codecs y mensajes.

| Registro | Archivo habitual | Cliente del ejemplo |
| --- | --- | --- |
| `Route.websocket(...)` | `routes/websocket.py` | `new WebSocket(...)`. |
| `Route.hub(...)` | `routes/websocket.py` | [`RealtimeClient` para JavaScript y TypeScript](/es/realtime/javascript-client). |
| `Route.get(...)` con una respuesta SSE | `routes/api.py` o `routes/web.py` | `new EventSource(...)`. |

Los archivos deben estar registrados en `app.withRouting(...)`. Su nombre no añade un prefijo a la URL ni sustituye el protocolo del registro. El [capítulo de rutas y ciclo de vida](/es/realtime/routing-and-lifecycle) incluye un ejemplo completo.

Incluye una sola vez el archivo de WebSocket en el registro actual de bootstrap/app.py. Conserva tus demás archivos de rutas. En este ejemplo el middleware existente RequestTimer solo se aplica a HTTP.

```python
app.withMiddleware(RequestTimer)

app.withRouting(
    web="routes/web.py",
    api="routes/api.py",
    websocket="routes/websocket.py",
)
app.create()
```

## Qué ocurre durante una conexión

En **WebSocket**, el kernel reserva un cupo, crea un scope de conexión y comprueba el handshake antes de ejecutar sus middlewares de socket. El handler acepta la conexión y permanece activo mientras intercambia mensajes. Al terminar se cierran la conexión, sus recursos y el scope.

En **Realtime**, ese mismo transporte entra en `HubRuntime`. El runtime registra la conexión, ejecuta `onConnect()` y, si puede continuar, acepta y envía `ready`. Cada invocación remota recibe un scope y una instancia de Hub nuevos. Al desconectar se cancelan las operaciones pendientes, se retiran la conexión y sus grupos y se ejecuta `onDisconnect()`.

En **SSE**, se procesa una petición HTTP habitual con sus middlewares y su perfil WEB o API. El controlador devuelve una respuesta cuyo productor se consume durante la entrega. El scope HTTP permanece disponible hasta finalizar la respuesta y su limpieza. Una desconexión cancela la producción SSE y cierra sus recursos.

Las guías específicas desarrollan estos ciclos con sus diagramas, errores y ejemplos. El kernel no aplica el mismo pipeline a las tres variantes.

En un hub que exige autenticación, rechaza las conexiones anónimas. Usa el identificador de conexión para la limpieza porque cada hook puede ejecutarse en una instancia distinta.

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

Espera a que termine el protocolo de conexión antes de invocar un método público del hub en el navegador.

```javascript
import { RealtimeClient } from "@orionis-framework/realtime-client";

const client = new RealtimeClient("/realtime/math");
try {
    await client.connect();
    console.log(await client.invoke("sum", [2, 3]));
} finally {
    await client.dispose();
}
```

## Peticiones, permisos y estado

Las conexiones WebSocket y los hubs **no restauran automáticamente la sesión HTTP ni ejecutan la autenticación de token de las rutas API**. Tampoco reciben los middlewares registrados mediante `app.withMiddleware(...)`. Utilizan los controles compartidos del handshake y los `WebSocketMiddleware` de su ruta.

Una cookie presente en el handshake o un origen permitido no equivale a una identidad autenticada. Establece la identidad y autoriza las operaciones que lo necesiten. La [guía WebSocket](/es/realtime/websocket) explica esa frontera.

SSE conserva el flujo HTTP correspondiente al archivo WEB o API. Los [middlewares HTTP](/es/http/middleware) y la autenticación de ese recorrido siguen siendo relevantes, aunque el cuerpo de la respuesta dure más que una petición ordinaria.

Los grupos Realtime seleccionan conexiones; no almacenan usuarios, mensajes ni permisos. El manager predeterminado y sus membresías pertenecen al worker actual. El [chat de ejemplo](/es/realtime/chat) usa un solo worker para que sus dos pestañas compartan el registro; la [guía de despliegue](/es/realtime/groups-and-deployment) explica las consecuencias de utilizar varios procesos.

## Recorrido de las guías

1. [Rutas y ciclo de vida](/es/realtime/routing-and-lifecycle): prepara los archivos, registra los endpoints y distingue parámetros de ruta, mensajes y argumentos RPC.
2. [Hubs y métodos remotos](/es/realtime/hubs-and-methods): declara operaciones, validación, dependencias y hooks.
3. [Instala el cliente desde npm](/es/realtime/javascript-client#instalar-desde-npm), define un [contrato tipado del Hub](/es/realtime/javascript-client#usar-typescript) para archivos `.ts` o `.tsx` y configura la reconexión, los plazos y los límites.
4. [Chat con salas](/es/realtime/chat): construye el servidor y una página JavaScript, abre dos pestañas y comprueba la difusión.
5. [Protocolo y streams](/es/realtime/protocol-and-streaming): correlaciona invocaciones, procesa eventos, consume streams y gestiona errores.
6. [Grupos y despliegue](/es/realtime/groups-and-deployment): selecciona destinatarios, publica desde otros componentes y configura límites.
7. [WebSocket](/es/realtime/websocket): implementa un handler de conexión y un cliente sin el contrato Realtime.
8. [Streaming y SSE](/es/realtime/streaming-and-sse): entrega progreso y otros eventos, consume el flujo y gestiona desconexiones.

Los ejemplos de navegador utilizan `RealtimeClient` o las APIs nativas `WebSocket`, `EventSource` y `fetch`, según el endpoint. Ejecútalos desde una página HTTP de tu aplicación con el origen y puerto de su servidor. Las conexiones seguras utilizan `wss:` para WebSocket y `https:` para SSE.

## Ejecutar y comprobar los ejemplos

Localiza los archivos de rutas que tu aplicación actual ya registra y añade allí el handler elegido. Conserva las demás rutas y políticas. Si realmente falta un contexto HTTP o WebSocket necesario, revisa el registro puntual descrito en su capítulo sin reconstruir el bootstrap. La consulta CLI siguiente es una comprobación opcional del inventario.

```bash
uv run orionis route:list
```

Con `APP_ENV=development`, el servidor de desarrollo utiliza un worker en Windows y Unix. Comprueba `/up` para verificar la respuesta HTTP y espera la trama `ready` para confirmar una conexión Realtime antes de invocar métodos. El cliente oficial espera ese handshake durante `connect()`.

Usa el origen HTTP de la aplicación para los ejemplos del navegador. Para Node.js, consulta [el cierre de conexiones con ASGI y RSGI](/es/realtime/groups-and-deployment#node-rsgi-shutdown).

La reconexión de `RealtimeClient` restaura el transporte conforme a sus límites configurados. Tras reconectar, vuelve a incorporar los grupos autorizados y restablece las suscripciones de tu aplicación. Las operaciones que requieran persistencia o recuperación de mensajes necesitan su propio almacenamiento y política de repetición.
