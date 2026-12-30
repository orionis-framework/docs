---
title: "Cliente para JavaScript y TypeScript"
description: "Instala Orionis Realtime Client desde npm y usa métodos de Hub, eventos, streams y componentes de React con tipos en proyectos .ts y .tsx."
editUrl: true
lastUpdated: false
---

Usa `@orionis-framework/realtime-client` para invocar métodos del Hub, escuchar eventos y consumir streams por una única conexión WebSocket. El paquete incluye [contratos de TypeScript](#usar-typescript) para proyectos `.ts` y `.tsx`. El código JavaScript existente puede seguir usando la misma API.

El [cliente](https://github.com/orionis-framework/realtime-client) implementa Realtime v1 para `Route.hub(..., protocol="json")`. Se distribuye como módulo ES sin dependencias de ejecución. Utiliza un navegador moderno o Node.js 22+ con `WebSocket`, `AbortController`, `TextEncoder` e iteradores asíncronos. Para otras rutas, consulta [WebSocket](/es/realtime/websocket) y [Server-Sent Events](/es/realtime/streaming-and-sse). Un Hub MessagePack requiere otro códec.

## Instalar desde npm

Ejecuta estos comandos en la carpeta que contiene el `package.json` de tu frontend. JavaScript y TypeScript utilizan el mismo paquete de npm.

```bash
npm install @orionis-framework/realtime-client@latest
npm ls @orionis-framework/realtime-client
```

Comprueba que `npm ls` muestre `@orionis-framework/realtime-client`. Guarda `package.json` y `package-lock.json` en el mismo commit para que `npm ci` instale la misma versión.

En Node.js o en un frontend con empaquetador, importa los símbolos por nombre desde la raíz del paquete.

```javascript
import { RealtimeClient, RemoteError } from "@orionis-framework/realtime-client";
```

El paquete no tiene exportación predeterminada ni entrada CommonJS. El WebSocket se abre al llamar a `connect()`. Si usas un empaquetador, pasa al [primer cliente](#primer-cliente-completo) o a [TypeScript](#usar-typescript).

### Prueba el hub incluido en Slim Realtime

En el [esqueleto Slim Realtime](/es/getting-started/installation), `routes/websocket.py` registra el `EchoHub` de `app/realtime/hubs/echo_hub.py`. Su método `echo` devuelve el mensaje sin cambios. Inicia la aplicación con `uv run orionis serve`. En el directorio del frontend donde instalaste el paquete, guarda esta prueba como `check-echo.mjs`.

```javascript
import { RealtimeClient } from "@orionis-framework/realtime-client";

const client = new RealtimeClient(process.argv[2]);
try {
    await client.connect();
    const result = await client.invoke("echo", ["Hello, Orionis!"]);
    console.log(result);
} finally {
    await client.dispose();
}
```

Ejecuta la prueba en otra terminal. Ajusta el dominio y el puerto según la dirección del servidor local.

```bash
node check-echo.mjs ws://127.0.0.1:8000/realtime/echo
```

Verás `Hello, Orionis!` y el proceso terminará. Si falla la conexión, revisa la ruta. El esqueleto también registra `/ws/echo` para clientes WebSocket nativos. Solo `/realtime/echo` utiliza el protocolo de hubs.

El registro de Python correspondiente en routes/websocket.py selecciona el códec JSON.

```python
from orionis.support.facades import Route

Route.hub("/realtime/math", MathHub, protocol="json")
```

### Servir el módulo desde Orionis

Si el frontend actual ya incluye o sirve este módulo, conserva esa integración y omite la copia. Para una página sin bundler, publica el módulo instalado mediante el flujo de archivos estáticos existente. El destino de ejemplo `storage/app/public/js/orionis-realtime.js` usa el disco público predeterminado; adáptalo al disco/ruta reales y conserva un asset existente que ya esté gestionado.

Este comando crea el directorio y copia el archivo utilizando Node.js; funciona desde PowerShell y desde una terminal Unix:

```bash
node --input-type=module -e "import { mkdir, copyFile } from 'node:fs/promises'; await mkdir('storage/app/public/js', { recursive: true }); await copyFile('node_modules/@orionis-framework/realtime-client/orionis-realtime.js', 'storage/app/public/js/orionis-realtime.js');"
```

`uv run orionis serve` monta el directorio público bajo `/static` por defecto. Con ese montaje, el módulo copiado está disponible en `/static/js/orionis-realtime.js`. La ruta explícita siguiente proporciona `/assets/orionis-realtime.js` cuando sirves el módulo mediante el enrutamiento de la aplicación. Vuelve a copiar el archivo cuando actualices la dependencia.

Este registro en `routes/web.py` sirve exclusivamente el archivo del cliente:

```python
from orionis.http import StreamingResponse, response
from orionis.support.facades import Route, Storage


async def realtime_client_module() -> StreamingResponse:
    """Stream the installed Realtime client module.

    Returns
    -------
    StreamingResponse
        JavaScript module with its media type and cache policy.
    """
    module = Storage.disk("public").file("js/orionis-realtime.js")
    await module.size()
    return response.stream(
        module.readStream(),
        media_type="text/javascript",
        headers={
            "Cache-Control": "no-cache",
            "X-Content-Type-Options": "nosniff",
        },
    )


Route.get("/assets/orionis-realtime.js", realtime_client_module)
```

Desde un `<script type="module">` de la vista, utiliza la URL servida:

```javascript
import { RealtimeClient } from "/assets/orionis-realtime.js";
```

También puedes utilizar tu servidor estático habitual. Expón solo el módulo y mantén `node_modules` fuera del directorio público. Para importar desde el paquete, utiliza su raíz. La subruta `@orionis-framework/realtime-client/orionis-realtime.js` no se exporta.

Los ejemplos siguientes utilizan el nombre del paquete con un empaquetador. En una vista HTML, cambia el origen de la importación a `/assets/orionis-realtime.js`, como en el [chat completo](/es/realtime/chat).

## Primer cliente completo

Este ejemplo utiliza el `MathHub` y la ruta `/realtime/math` del capítulo [Hubs y métodos remotos](/es/realtime/hubs-and-methods#personalizar-un-hub-aliases-y-valores-predeterminados). Su método remoto `sum` recibe `first` y `second` y devuelve la suma.

<!-- realtime-example: connect -->

```javascript
import { RealtimeClient } from "@orionis-framework/realtime-client";

const client = new RealtimeClient("/realtime/math");

try {
    await client.connect();
    console.log("Connection:", client.connectionId);
    const total = await client.invoke("sum", [2, 3]);
    console.log("Total:", total); // 5
} catch (error) {
    console.error("Realtime:", error.code, error.message);
} finally {
    await client.dispose();
}
```

El recorrido es el siguiente:

1. `new RealtimeClient(...)` prepara la instancia. No abre una conexión.
2. `connect()` resuelve la URL, abre WebSocket y espera un mensaje Realtime `ready` válido.
3. `invoke()` envía la llamada y devuelve una promesa con su resultado JSON. El cliente genera y correlaciona los identificadores.
4. `dispose()` cierra definitivamente esta instancia y libera sus registros.

El ejemplo termina después de una llamada. En una pantalla interactiva conserva el cliente mientras se utilice y dispón de él al desmontarla. El [chat con salas](/es/realtime/chat) muestra ese uso continuo.

```mermaid
sequenceDiagram
    participant A as Aplicación JavaScript
    participant C as RealtimeClient
    participant H as Hub Orionis
    A->>C: new RealtimeClient(url)
    Note over C: idle, sin conexión abierta
    A->>C: await connect()
    C->>H: Abrir WebSocket y esperar admisión
    H-->>C: ready con connection_id
    C-->>A: connected, connect() resuelve
    A->>C: await invoke("sum", [2, 3])
    C->>H: invoke con identificador
    H-->>C: completion con el mismo identificador
    C-->>A: Resultado JSON
    A->>C: await dispose()
    C->>H: Solicitar cierre
    C-->>A: disposed, cierre local finalizado
```

## Usar TypeScript

El cliente incluye [`index.d.ts`](https://github.com/orionis-framework/realtime-client/blob/master/index.d.ts) en el paquete. La misma importación funciona en archivos `.ts` y `.tsx` con resolución de módulos NodeNext o Bundler. El cliente no requiere un paquete `@types` adicional.

### Definir un Hub en TypeScript

Para el [chat con salas](/es/realtime/chat), guarda este módulo como `chat.ts`. El navegador envía un borrador a `publish`. El Hub devuelve el recuento de entregas y emite por separado el evento `message` con la sala y el remitente.

```typescript
import { RealtimeClient } from "@orionis-framework/realtime-client";

type Draft = { author: string; text: string };
type Message = Draft & { room: string; sender: string };
type Delivery = { delivered: number; failed: number };

type ChatHub = {
    methods: { publish: { args: [message: Draft]; result: Delivery } };
    events: { message: [message: Message] };
};

export function createChat() {
    return new RealtimeClient<ChatHub>("/realtime/chat/lobby");
}

export async function publish(client: RealtimeClient<ChatHub>, draft: Draft) {
    await client.connect();
    const delivery = await client.invoke("publish", [draft]);
    return delivery;
}
```

TypeScript infiere `Promise<Delivery>` para `publish`. Antes de ejecutar el código detecta errores como `client.invoke("publsh", [draft])` o un borrador sin `author`. El nombre del método determina el tipo del resultado. Declara el contrato en `RealtimeClient<ChatHub>` y llama a `invoke` sin argumento de tipo.

Cada sección es opcional. Al declararla, limitas las llamadas de esa sección a los nombres que indiques. Las secciones omitidas mantienen la API JSON dinámica. Estas entradas corresponden a distintos Hubs de los ejemplos de esta página.

| Sección | Entrada del contrato | Tipo inferido |
|---|---|---|
| `methods` | `search: { args: [term: string]; kwargs?: { limit: number }; result: { term: string; limit: number } }` | `invoke("search", ["Orionis"], { kwargs: { limit: 5 } })` devuelve una promesa con el resultado. |
| `streams` | `updates: { args: [count: number]; item: number }` | `stream("updates", [3])` devuelve `RealtimeStream<number>`. |
| `events` | `message: [message: Message]` | `on("message", …)` pasa al listener una tupla con un mensaje. |
| `handlers` | `confirmAction: { args: [request: { question: string }]; result: boolean }` | `handle("confirmAction", …)` espera una función que devuelva `boolean` o `Promise<boolean>`. |

Usa `kwargs?` para argumentos con nombre opcionales y `kwargs` cuando deban aparecer en las opciones. Si el método solo requiere argumentos con nombre, pasa `[]` como segundo argumento de `invoke` y `{ kwargs: ... }` como tercero.

### Suscribirse en React con TSX

En un proyecto React, guarda `LatestMessage.tsx` junto a `chat.ts`. Este componente crea una conexión cada vez que se monta. La suscripción se registra antes de conectar para recibir el primer evento.

```tsx
import { useEffect, useState } from "react";
import { createChat } from "./chat.js";

export function LatestMessage() {
    const [latest, setLatest] = useState("");

    useEffect(() => {
        const client = createChat();
        const unsubscribe = client.on("message", ([message]) => {
            setLatest(message.author + ": " + message.text);
        });
        void client.connect().catch((error) => {
            if (client.state !== "disposed") console.error(error);
        });

        return () => {
            unsubscribe();
            void client.dispose();
        };
    }, []);

    return <output>{latest}</output>;
}
```

El listener recibe `[Message]`. Al desestructurar la tupla, `message` tiene el tipo `Message`. Si la aplicación comparte un cliente, cancela la suscripción al desmontar el componente y deja que el propietario de la conexión llame a `dispose()`.

### Validar resultados JSON dinámicos

Sin contrato, `invoke()` devuelve `Promise<JsonValue>` y los streams entregan valores `JsonValue`. Este ejemplo comprueba el resultado de `MathHub.sum` antes de llamar a `toFixed()`.

```typescript
import {
    RealtimeClient,
    type JsonValue,
} from "@orionis-framework/realtime-client";

function requireNumber(value: JsonValue): number {
    if (typeof value !== "number" || !Number.isFinite(value)) {
        throw new TypeError("Expected a finite number");
    }
    return value;
}

const client = new RealtimeClient("/realtime/math");

try {
    await client.connect();
    const result: JsonValue = await client.invoke("sum", [2, 3]);
    const total = requireNumber(result);
    console.log(total.toFixed(2)); // "5.00"
} finally {
    await client.dispose();
}
```

Los contratos del Hub se comprueban al compilar. Valida los datos externos en tiempo de ejecución aunque TypeScript conozca la estructura esperada. Una aserción como `as MyResult` omite esa comprobación. Mantén la validación de esquemas y la autorización en el servidor.

## Construir la conexión

La firma es `new RealtimeClient(url, options?)`. El primer argumento admite una cadena, un objeto `URL` o una función que produzca cualquiera de esos valores. El segundo configura el transporte, sus plazos y sus límites.

### URL relativa o absoluta

En un navegador puedes utilizar una ruta del mismo origen:

```javascript
const client = new RealtimeClient("/realtime/chat/lobby");
```

Las URL relativas se resuelven con `location.href`; `http:` y `https:` se convierten a `ws:` y `wss:`. Si el frontend y Orionis tienen distintos orígenes, indica el servidor de Orionis explícitamente:

```javascript
const client = new RealtimeClient(
    new URL("wss://api.example.com/realtime/chat/lobby"),
);
```

Sustituye ese dominio por el de tu aplicación. En Node.js utiliza una URL absoluta. El cliente rechaza credenciales en la URL y fragmentos, incluso un `#` al final.

Si la página y el Hub utilizan orígenes distintos, añade el origen HTTP(S) de la página a los [orígenes permitidos](/es/realtime/websocket#configuración-orígenes-y-diferencias-de-transporte) del servidor. Por ejemplo, si Vite sirve la página en `http://localhost:5173`, incluye ese origen exacto en `CORS_ALLOW_ORIGINS`.

### Calcular la URL en cada intento

Una fábrica permite construir la URL de nuevo al conectar o reconectar. Este ejemplo selecciona una sala mediante una variable de la aplicación:

```javascript
let selectedRoom = "lobby";

const client = new RealtimeClient(({ attempt, signal }) => {
    signal.throwIfAborted();
    console.log("Transport attempt:", attempt);
    return new URL(
        "/realtime/chat/" + encodeURIComponent(selectedRoom),
        location.href,
    );
});

await client.connect();

// Para cambiar de sala, inicia una nueva conexión con la URL actualizada.
await client.stop();
selectedRoom = "python-help";
await client.connect();

// Cuando termine la pantalla:
await client.dispose();
```

La función también puede ser `async` y devolver una promesa. Si realiza trabajo cancelable, debe respetar `signal`. `attempt` vale `0` en la conexión inicial y `1` en el primer reintento; cuenta fallos consecutivos y se reinicia después de conectar satisfactoriamente.

La URL se conserva durante una conexión: cambiar `selectedRoom` no mueve una conexión ya abierta. Para el chat documentado, el servidor incorpora la nueva conexión al grupo indicado por la URL desde `onConnect()`.

El plazo `connectTimeoutMs` incluye la ejecución de la fábrica. El cliente admite hasta 32 fábricas todavía sin resolver; una función que ignore la cancelación no puede detenerse por la fuerza.

### Esperar la disponibilidad

Llama `await client.connect()` antes de `invoke()` o `stream()`. Un WebSocket abierto todavía puede estar esperando la admisión del hub.

Las llamadas concurrentes a `connect()` comparten una promesa. Si la conexión está activa, se reutiliza. Mientras se espera el cierre de un socket que ha fallado, `connect()` puede rechazar con `not_connected` aunque el estado aún sea `connected`. Durante los reintentos, la promesa original sigue pendiente y `connectTimeoutMs` se aplica a cada intento.

## Estados y observadores

`client.state` permite consultar el estado actual. `client.connectionId` contiene la identidad asignada por el servidor únicamente en `connected`; en los demás estados devuelve `null`.

| Estado | Significado para la aplicación |
|---|---|
| `idle` | No hay una conexión activa. Puedes llamar `connect()`. |
| `connecting` | Está resolviendo la URL, abriendo el transporte o esperando `ready`. |
| `connected` | Se pueden iniciar invocaciones y streams. |
| `reconnecting` | Perdió el transporte o falló un intento y está intentando recuperarlo. |
| `stopping` | Está terminando el cierre solicitado. |
| `disposed` | La instancia terminó definitivamente; crea otra si necesitas una nueva conexión. |

Registra los observadores antes de conectar:

```javascript
function updateState({ state, previous, attempt }) {
    console.log(previous, "->", state, "attempt:", attempt);
}

console.log("Initial state:", client.state);
const removeState = client.onState(updateState);
const removeError = client.onError((error) => {
    console.error("Transport or callback:", error.code);
});

// Al retirar los observadores:
removeState();
removeError();
```

`onState()` informa cambios, sin emitir automáticamente una copia del estado inicial. Varios intentos mientras continúa en `reconnecting` no producen un evento por intento. Al recibir `ready`, el contador se reinicia y el evento `connected` lleva `attempt: 0`; para detectar una recuperación utiliza `previous === "reconnecting"`.

Mantén los observadores breves. Si devuelven una promesa, se omiten notificaciones mientras esa misma función siga pendiente; no constituyen un historial. Un fallo de `onState` se comunica a `onError` y un fallo del propio observador de errores se contiene.

## Invocar métodos remotos

La firma es `client.invoke(target, args?, options?)`. Por defecto devuelve `Promise<JsonValue>`. Con un [contrato de TypeScript](#usar-typescript), `invoke` infiere el resultado de cada método.

- `target` es el nombre expuesto por `@remote`. En `MathHub` se utiliza `"sum"`, aunque el método Python se llame `add`.
- `args` es un array de argumentos posicionales. Si se omite, equivale a `[]`.
- `options.kwargs` es un objeto con argumentos por nombre. Utiliza los nombres de los parámetros Python.
- Los servicios inyectados por Orionis no se incluyen en `args` ni en `kwargs`.

Con una conexión al `MathHub` anterior:

```javascript
await client.invoke("sum", [3]); // 5: second conserva su valor predeterminado.
await client.invoke("sum", [2], { kwargs: { second: 3 } }); // 5.
await client.invoke("sum", [], {
    kwargs: { first: 2, second: 3 },
}); // 5.
```

### Parámetros que solo se envían por nombre

El `SearchHub` del capítulo [Hubs](/es/realtime/hubs-and-methods#argumentos-y-valores-permitidos) expone `search(term, *, limit=10)` en `/realtime/search`. `limit` debe ir en `kwargs`:

<!-- realtime-example: kwargs -->

```javascript
import { RealtimeClient } from "@orionis-framework/realtime-client";

const client = new RealtimeClient("/realtime/search");

try {
    await client.connect();
    const result = await client.invoke("search", ["Orionis"], {
        kwargs: { limit: 5 },
    });
    console.log("Search:", result); // { term: "Orionis", limit: 5 }
} finally {
    await client.dispose();
}
```

Envía cada parámetro una sola vez. Tanto `args` como `kwargs` admiten hasta 64 entradas cada uno. Las claves de `kwargs` deben tener entre 1 y 128 puntos de código Unicode.

En `invoke`, `stream`, `on` y `handle`, usa el identificador público de Python que expone el Hub o el cliente, con un máximo de 128 puntos de código Unicode. Un guion bajo inicial, un punto, un espacio o un guion provocan un `TypeError` local. Por ejemplo, `new_message` es válido y `new-message` es inválido.

El servidor valida las anotaciones y los schemas antes de ejecutar el método. `invalid_arguments` indica problemas de vinculación y `validation_error` indica datos que no satisfacen los tipos o reglas.

El servidor declara el límite como argumento por nombre en el método remoto. Este ejemplo filtra una lista en memoria en el hub de búsqueda.

```python
from orionis.realtime import Hub, remote

class SearchHub(Hub):
    @remote
    async def search(self, term: str, *, limit: int = 10) -> list[str]:
        titles = ["Orionis", "Orionis Realtime", "Python"]
        matches = [t for t in titles if term.casefold() in t.casefold()]
        return matches[:max(0, limit)]
```

### Datos que puedes enviar y recibir

El contrato es JSON: `null`, booleanos, cadenas, números finitos, arrays densos y objetos simples. El cliente copia los argumentos al iniciar la operación; modificarlos posteriormente no cambia la trama preparada.

Convierte explícitamente los valores que no pertenecen a JSON:

```javascript
const data = {
    created_at: new Date().toISOString(),
    external_id: 9007199254740993n.toString(),
    optional_value: null,
};
```

Este objeto solo se puede enviar a un método cuyo contrato acepte esos campos. No lo pases al `publish` del chat, que espera exclusivamente su estructura de mensaje.

Se rechazan `undefined`, `Date`, `BigInt`, números no finitos, ciclos, getters, arrays dispersos y objetos de clases. Los números usan la precisión de `Number`; representa como cadenas los identificadores enteros que excedan el rango seguro. Las cadenas y las claves de objetos con un sustituto UTF-16 sin pareja provocan un `TypeError` local.

## Plazos y cancelación de una llamada

Estas opciones se aplican tanto a `invoke()` como a `stream()`:

| Opción | Unidad y comportamiento |
|---|---|
| `kwargs` | Argumentos por nombre; objeto JSON, vacío si se omite. |
| `timeoutMs` | Plazo total **local**, en milisegundos, incluida la cola de envío. Usa `invocationTimeoutMs` por defecto; `0` lo desactiva. |
| `serverTimeout` | Plazo solicitado **al servidor**, en segundos; positivo y puede ser fraccionario. Si se omite, conserva la política del servidor. |
| `signal` | `AbortSignal` de la operación. No cancela las demás llamadas ni cierra el cliente. |

Por ejemplo, sobre una conexión al `MathHub`:

```javascript
const result = await client.invoke("sum", [2, 3], {
    timeoutMs: 5000,
    serverTimeout: 4,
});
```

Son dos plazos independientes. `serverTimeout` debe respetar `REALTIME_INVOCATION_TIMEOUT` de Orionis; cambiarlo no modifica el timer local. Desactivar `timeoutMs` tampoco desactiva los controles del servidor.

### Cancelar con AbortController

```javascript
const controller = new AbortController();
const pending = client.invoke("sum", [2, 3], {
    signal: controller.signal,
    timeoutMs: 5000,
});

controller.abort("The screen was closed");

try {
    await pending;
} catch (error) {
    console.log(error.code); // aborted
    console.log(error.cause); // Motivo local de cancelación.
}
```

Si la señal ya estaba abortada, no se inicia trabajo. Si se cancela antes de enviar la llamada, se retira de la cola; si ya se envió y sigue disponible la conexión, se solicita su cancelación en el servidor.

Un plazo agotado o una cancelación **no revierten efectos ya realizados**. Tampoco prueban que la operación no haya ocurrido. La aplicación debe reconciliar el resultado de operaciones con efectos persistentes.

## Escuchar eventos enviados por el servidor

`client.on(target, handler)` recibe los eventos `send` del hub. El callback recibe un **array de argumentos**, incluso cuando el evento lleva un solo objeto.

Con el [chat documentado](/es/realtime/chat), `publish` es el método invocado y `message` es el evento difundido:

<!-- realtime-example: events -->

```javascript
import { RealtimeClient } from "@orionis-framework/realtime-client";

const client = new RealtimeClient("/realtime/chat/lobby");
const removeMessage = client.on("message", ([message]) => {
    console.log("Message:", message.author, message.text);
});

try {
    await client.connect();
    const delivery = await client.invoke("publish", [{
        author: "Ada",
        text: "Hello Orionis",
    }]);
    console.log("Delivery:", delivery);
} finally {
    removeMessage();
    await client.dispose();
}
```

Registra el listener antes de conectar o de invocar acciones que puedan publicar eventos. Un evento no es el resultado de la última invocación y no se correlaciona por el orden de llegada. En el chat, el texto se muestra al recibir `message`; el resultado de `publish` informa entregas al transporte, sin añadir otra copia del texto.

Puedes registrar varias funciones diferentes para un evento. Registrar exactamente la misma función otra vez no la duplica: el segundo registro devuelve una desuscripción vacía. Conserva la función devuelta por el registro original.

La desuscripción es idempotente y detiene entregas futuras. No cancela un callback que ya empezó. Los eventos solo reciben `args`; el contexto con `signal` corresponde a `handle()`.

## Responder a llamadas del servidor

`client.handle(target, handler)` registra una función que el hub puede invocar en ese navegador. No expone otro método Python ni registra una ruta HTTP.

El [`ConfirmationHub`](/es/realtime/protocol-and-streaming#invocar-un-método-del-navegador) expone `ask` y solicita `confirmAction` al cliente:

<!-- realtime-example: callback -->

```javascript
import { RealtimeClient } from "@orionis-framework/realtime-client";

const client = new RealtimeClient("/realtime/confirmation");
const removeConfirmation = client.handle(
    "confirmAction",
    async ([{ question }], { signal, connectionId }) => {
        console.log("Confirmation on:", connectionId);
        if (signal.aborted) return false;
        return window.confirm(question);
    },
);

try {
    await client.connect();
    console.log("Confirmed:", await client.invoke("ask"));
} finally {
    removeConfirmation();
    await client.dispose();
}
```

El handler recibe `(args, context)`:

| Valor | Uso |
|---|---|
| `args` | Array de datos enviados por el servidor. |
| `context.connectionId` | Identidad de la conexión en la que empezó el callback. |
| `context.signal` | Señal para cancelar trabajo cuando vence `callbackTimeoutMs` o termina esa conexión. |

Devuelve un valor JSON o una promesa que lo produzca; `undefined` se envía como `null`. El cliente prepara la respuesta y correlaciona el resultado. Una excepción o un resultado no serializable produce una respuesta de error saneada para el servidor y un aviso local.

La función del ejemplo devuelve una promesa por ser `async`, pero `window.confirm` sigue siendo un diálogo síncrono bloqueante. Para una interacción prolongada utiliza la interfaz asíncrona de tu aplicación y respeta `signal`; el cliente no puede interrumpir JavaScript bloqueante.

El plazo del callback local y el de `self.clients.caller.invoke(...)` en el servidor son independientes. La expiración del plazo remoto no se transmite automáticamente como un aborto del handler del navegador. Configura ambos de acuerdo con la interacción.

Solo se admite un handler por nombre. Intentar registrar otro sin retirar el anterior lanza `TypeError`. La función de desuscripción impide llamadas futuras; una llamada ya iniciada continúa con su propia señal y plazo. Lanzar `RemoteError` desde un handler tampoco permite escoger arbitrariamente el código enviado al servidor: se aplica la política de errores del cliente.

## Consumir streams

Utiliza `client.stream(target, args?, options?)` cuando el método del hub produce una secuencia asíncrona. El [`FeedHub`](/es/realtime/protocol-and-streaming#streams-progreso-de-una-operación) de la guía de protocolo publica `updates(count)` en `/realtime/feed`.

<!-- realtime-example: stream -->

```javascript
import { RealtimeClient } from "@orionis-framework/realtime-client";

const client = new RealtimeClient("/realtime/feed");

try {
    await client.connect();
    const updates = client.stream("updates", [3], { timeoutMs: 10000 });
    for await (const value of updates) {
        console.log("Update:", value); // 0, 1, 2.
    }
    console.log("Stream finished");
} finally {
    await client.dispose();
}
```

`stream()` inicia la invocación **al crearlo**, antes del primer `next()`. Consume el iterador o cancélalo; no lo crees para guardarlo indefinidamente sin leer.

`timeoutMs` limita la vida total del stream, no el intervalo entre elementos. Para un stream deliberadamente prolongado puedes utilizar `timeoutMs: 0` y conservar una señal o referencia para cancelarlo.

### Terminar antes con break

Salir de `for await` con `break` llama a `return()`: libera los elementos pendientes y solicita cancelar el trabajo restante.

<!-- realtime-example: cancel-stream -->

```javascript
import { RealtimeClient } from "@orionis-framework/realtime-client";

const client = new RealtimeClient("/realtime/feed");

try {
    await client.connect();
    for await (const value of client.stream("updates", [100])) {
        console.log("Update:", value);
        if (value === 2) break;
    }
} finally {
    await client.dispose();
}
```

### Cancelación explícita y lectura manual

Sobre un cliente conectado a `FeedHub`:

```javascript
const controller = new AbortController();
const updates = client.stream("updates", [100], {
    signal: controller.signal,
    timeoutMs: 0,
});

try {
    const first = await updates.next();
    if (!first.done) console.log(first.value);
    controller.abort("The user stopped the feed");
    await updates.next(); // Rechaza con AbortError.
} catch (error) {
    console.log(error.code);
} finally {
    await updates.return();
}
```

También puedes llamar `updates.cancel(reason)` sin un `AbortController`. Rechaza las lecturas con `AbortError` y conserva el motivo en `cause` local, sin transmitirlo. `return()` finaliza limpiamente y libera buffers incluso si ya hubo una terminación. `throw(error)` cancela y devuelve una promesa rechazada. Conserva una instancia de `Error` y envuelve otros valores en `RealtimeError` con el valor original en `cause`. Captura ese rechazo cuando utilices el método.

Solo se admite **un `next()` pendiente por iterador**. No hagas `Promise.all([updates.next(), updates.next()])`: la lectura adicional rechaza con código `concurrent_next`.

Si el productor falla después de enviar elementos, el iterador entrega en orden los que quedan en el búfer. La siguiente lectura rechaza con `RemoteError`. Una finalización correcta también conserva los elementos pendientes. La cancelación local los descarta. Si el servidor rechaza la operación antes de iniciar el stream, la primera lectura informa del error.

Cada stream tiene un límite de elementos y bytes esperando al consumidor. Si lo supera, recibe `LimitError` y se solicita cancelar el productor. El protocolo no implementa créditos de consumo: estos límites acotan la cola de la aplicación, sin garantizar que el navegador no haya recibido datos previamente.

Usa flujos independientes para las dos formas de terminar. Ejecuta una sola lectura a la vez por iterador.

```javascript
const first = client.stream("updates", [100]);
await first.next();
first.cancel("Screen closed");

const second = client.stream("updates", [100]);
try {
    await second.next();
    await second.throw(new Error("Cannot render item"));
} catch (error) {
    console.error(error.message);
}
```

## Manejar errores de operaciones y del cliente

Usa `try/catch` en cada invocación o consumo de stream. `onError()` permite observar problemas de transporte, protocolo y callbacks; no captura por ti las promesas rechazadas ni emite necesariamente cada error individual de negocio.

Este ejemplo distingue un rechazo remoto de un error de uso local:

<!-- realtime-example: errors -->

```javascript
import {
    RealtimeClient,
    RemoteError,
} from "@orionis-framework/realtime-client";

const client = new RealtimeClient("/realtime/math");

try {
    await client.connect();

    try {
        await client.invoke("missingMethod");
    } catch (error) {
        if (!(error instanceof RemoteError)) throw error;
        console.log("Remote:", error.code); // method_not_found
    }

    try {
        await client.invoke("sum", "invalid");
    } catch (error) {
        if (!(error instanceof TypeError)) throw error;
        console.log("Local:", error.name); // TypeError
    }
} finally {
    await client.dispose();
}
```

`invoke()` es asíncrono: incluso sus errores de preparación rechazan una promesa. `stream()` puede lanzar al construir el iterador; incluye también esa creación dentro del `try`.

### Clases de error

| Clase exportada | Cuándo tratarla |
|---|---|
| `RemoteError` | El servidor terminó la operación con un error. Conserva su código remoto. |
| `ConnectionError` | No hay disponibilidad, falló el transporte o se detuvo/dispuso la instancia. |
| `TimeoutError` | Expiró un plazo local de operación, envío o callback. |
| `AbortError` | La operación se canceló localmente. |
| `LimitError` | Se agotó un presupuesto de operaciones, buffers, registros o trabajo. |
| `ProtocolError` | Se recibió un mensaje incompatible o se utilizó un resultado escalar como stream, o viceversa. |
| `RealtimeError` | Clase base y fallos del cliente como `callback_error` o `concurrent_next`. |
| `TypeError` nativo | Argumentos u opciones de configuración incorrectos. |

Las clases del paquete se importan desde `@orionis-framework/realtime-client`. Utiliza `instanceof` para distinguirlas: un `RemoteError` con `code === "timeout"` representa un plazo del servidor y no es un `TimeoutError` local.

Los errores propios del cliente incluyen `not_connected`, `connect_failed`, `connect_timeout`, `connection_lost`, `heartbeat_timeout`, `send_failed`, `send_timeout`, `stopped`, `disposed`, `aborted` y `limit_exceeded`. Un `connect_failed` puede conservar en `cause` el error de la fábrica o de la URL.

Entre los códigos remotos están `method_not_found`, `invalid_arguments`, `validation_error`, `busy`, `unauthorized`, `forbidden`, `timeout`, `cancelled`, `client_error` y `internal_error`, además de los definidos por tu aplicación. El servidor sanea sus mensajes: muestra explicaciones de interfaz según el código, sin depender de un texto de diagnóstico. [Protocolo y streams](/es/realtime/protocol-and-streaming#errores-y-plazos) explica esos rechazos.

## Configurar la reconexión

La política se configura al construir el cliente:

```javascript
const client = new RealtimeClient("/realtime/chat/lobby", {
    reconnect: {
        enabled: true,
        maxAttempts: 5,
        initialDelayMs: 1000,
        maxDelayMs: 15000,
        factor: 2,
        jitter: 0.2,
    },
});
```

`initialDelayMs` establece la primera espera; `factor` aumenta las siguientes hasta `maxDelayMs`. `jitter` aplica variación aleatoria para que varias conexiones no vuelvan al mismo tiempo. `maxAttempts` limita los reintentos de fallos consecutivos, no todas las reconexiones durante la vida del cliente; la cuenta se reinicia al recibir un nuevo `ready`.

Con `reconnect: { enabled: false }`, una pérdida deja la instancia en `idle` y puedes decidir cuándo llamar otra vez `connect()`. `stop()` y `dispose()` siempre cancelan la recuperación automática.

Cuando un evento `error` del WebSocket va seguido de una trama de cierre, el código observado determina si se reintenta la conexión. Los códigos de cierre observados `1001`, `1006`, `1011`, `1012`, `1013` y `1014` permiten reintentos, además de fallos de conexión, envío y heartbeat. Un cierre observado normal `1000`, de política `1008`, privado `4xxx` o un mensaje de protocolo malformado termina la recuperación automática. RSGI puede comunicar cierres iniciados por el servidor como `1000`, por lo que la aplicación puede necesitar decidir cuándo llamar explícitamente a `connect()`.

Un rechazo del upgrade HTTP, incluido `403`, puede aparecer ante el navegador como cierre anormal `1006`, ocultando el estado HTTP. Ese fallo sigue la política de reconexión. `reconnect.maxAttempts: 2` permite el intento inicial más dos reintentos antes de rechazar `connect()`. Revisa la política de admisión y los logs del servidor cuando una conexión rechazada repetidamente continúe reintentando.

El servidor captura el contexto de autenticación durante el handshake y lo bifurca para las invocaciones. El protocolo Realtime carece de mensajes de login o renovación de credenciales. Autoriza las operaciones sensibles y aplica la expiración de credenciales en el código de aplicación. Después de renovar credenciales mediante el flujo de autenticación de la aplicación, reconecta cuando necesites una identidad de handshake actualizada. WebSocket del navegador acepta una URL y subprotocolos, mientras el navegador controla las cabeceras del handshake. [API WebSocket del navegador](https://developer.mozilla.org/en-US/docs/Web/API/WebSocket)

### Recuperar el estado de la aplicación

Las suscripciones JavaScript permanecen registradas, pero las llamadas y streams pendientes se rechazan al perder la conexión. **El cliente no reenvía operaciones**, recupera mensajes perdidos ni repite automáticamente el contenido de un stream.

Utiliza el cambio de estado para iniciar la reconciliación que necesite tu aplicación. Sobre un cliente conectado a `MathHub`:

```javascript
const removeState = client.onState(({ state, previous }) => {
    if (state === "connected" && previous === "reconnecting") {
        void refreshAfterReconnect();
    }
});

async function refreshAfterReconnect() {
    try {
        const total = await client.invoke("sum", [2, 3]);
        console.log("Refreshed:", total);
    } catch (error) {
        console.error("Refresh failed:", error.code);
    }
}
```

En una aplicación real, sustituye esa consulta por una operación de lectura de tu dominio. Conserva un mecanismo de idempotencia y reconciliación en el servidor antes de repetir escrituras cuyo resultado se haya perdido.

Una conexión recuperada recibe otra `connectionId`. Sus grupos pertenecían a la conexión anterior: en el chat, `onConnect()` vuelve a unirla a la sala de su URL. Otros grupos dinámicos requieren el procedimiento de tu aplicación; el cliente no incorpora un método genérico `join()`.

Vuelve a unir la conexión a un grupo elegido por el servidor en el hub de Python tras cada conexión autorizada. El navegador solo necesita reconectarse.

```python
from orionis.realtime import Hub

class NewsHub(Hub):
    async def onConnect(self):
        await self.groups.join("news")
```

## Detener, reiniciar y disponer

`stop()` detiene el transporte, cancela reintentos y rechaza las operaciones pendientes. Conserva eventos, métodos y observadores registrados para permitir un reinicio:

<!-- realtime-example: stop-restart -->

```javascript
import { RealtimeClient } from "@orionis-framework/realtime-client";

const client = new RealtimeClient("/realtime/math");

try {
    await client.connect();
    const previousId = client.connectionId;
    console.log("Before stop:", await client.invoke("sum", [2, 3]));

    await client.stop();
    console.log("Stopped:", client.state); // idle

    await client.connect();
    console.log("New connection:", client.connectionId !== previousId);
    console.log("After restart:", await client.invoke("sum", [2, 3]));
} finally {
    await client.dispose();
}
```

`dispose()` es definitivo: limpia registros y termina en `disposed`. Después no puedes conectar, invocar ni registrar nuevos handlers en esa instancia. Crea otra para un nuevo ciclo de vida.

Ambas operaciones tienen una espera local acotada por `closeTimeoutMs`. La API WebSocket del navegador no permite forzar la terminación física inmediata de TCP, ni JavaScript permite detener por la fuerza una función bloqueante.

### Integración con una pantalla

Utiliza una instancia mientras su pantalla o componente la necesite:

- Inicializa la interfaz con `client.state` y escucha `onState`; habilita envíos solo cuando esté `connected`.
- Captura también el rechazo de cada operación: un estado consultado previamente no garantiza que la conexión continúe disponible.
- Conserva y ejecuta las funciones de desuscripción cuando retires un consumidor. Eliminar un listener no dispone del cliente compartido.
- Utiliza `AbortController` para el trabajo de esa pantalla y aborta sus llamadas al retirarla.
- Si la pantalla es propietaria de la instancia, termina con `await client.dispose()`. Si otra pantalla comparte el cliente, libera solo tus suscripciones y operaciones.
- En una página que se conserva en la caché del navegador, puedes detener con `pagehide` y reconectar en `pageshow`. El [chat completo](/es/realtime/chat) implementa ese recorrido sin duplicar registros.

## Usar el cliente desde Node.js

Este cliente Node opcional es un diagnóstico para el `MathHub` ya registrado, no un paso de arranque de la aplicación. Utiliza el paquete instalado del proyecto y un runtime Node que cumpla `engines`. Guárdalo como `client.mjs` y pasa la URL WebSocket actual como primer argumento, o proporciona `ORIONIS_REALTIME_URL` a ese proceso cliente; no se supone un host predeterminado.

Utiliza el endpoint WebSocket de tu aplicación. Sigue las [comprobaciones de cierre para ASGI y RSGI](/es/realtime/groups-and-deployment#node-rsgi-shutdown). Esperar a `dispose()` cierra el cliente local.

<!-- realtime-example: node -->

```javascript
import { RealtimeClient } from "@orionis-framework/realtime-client";

const endpoint = process.env.ORIONIS_REALTIME_URL || process.argv[2];
if (!endpoint) {
    throw new TypeError("Pass the existing application WebSocket URL as an argument or ORIONIS_REALTIME_URL.");
}
const client = new RealtimeClient(endpoint);

try {
    await client.connect();
    console.log("Total:", await client.invoke("sum", [2, 3]));
} catch (error) {
    console.error("Realtime:", error.code, error.message);
    process.exitCode = 1;
} finally {
    await client.dispose();
}
```

El ejemplo permite proporcionar otra dirección mediante `ORIONIS_REALTIME_URL`, una variable elegida por esta aplicación, no una configuración automática del paquete. No utiliza `location`, `window` ni otras APIs de una página.

## Referencia de configuración

Las opciones se fijan en el constructor. Los valores predeterminados siguientes corresponden a la implementación; cambiar opciones de una instancia no es una API soportada.

### Conexión y plazos

| Opción | Predeterminado | Uso |
|---|---|---|
| `connectTimeoutMs` | `10000` | Resolver la URL, abrir y completar el handshake de cada intento. |
| `closeTimeoutMs` | `1000` | Espera local del cierre. |
| `invocationTimeoutMs` | `30000` | Plazo local predeterminado de llamadas y streams; `0` lo desactiva. |
| `callbackTimeoutMs` | `30000` | Plazo de callbacks de eventos y métodos del cliente. |
| `heartbeatIntervalMs` | `30000` | Intervalo de `ping` de aplicación; `0` desactiva heartbeat. |
| `heartbeatTimeoutMs` | `10000` | Espera de `pong` después de enviar el ping. |
| `sendTimeoutMs` | `10000` | Espera máxima de una escritura bloqueada en la cola. |

Los plazos son milisegundos enteros finitos, hasta `2147483647`. Solo las opciones indicadas admiten `0` para desactivar su comportamiento. Un heartbeat comprueba capacidad de respuesta; las pestañas suspendidas pueden retrasar timers y la recuperación requiere un nuevo handshake.

### Capacidad, datos y buffers

| Opción | Predeterminado | Qué limita |
|---|---|---|
| `maxPendingInvocations` | `128` | Llamadas y streams activos en conjunto. |
| `maxConcurrentHandlers` | `32` | Callbacks de eventos y métodos del cliente, incluso entre conexiones. |
| `maxMessageBytes` | `1048576` | Máximo de bytes UTF-8 por mensaje en ambos sentidos. Las tramas entrantes se miden antes de analizar el JSON. |
| `maxQueuedBytes` | `2097152` | Bytes en la cola local de envío. |
| `maxBufferedAmount` | `262144` | Umbral para pausar nuevas escrituras al WebSocket. Admite `0`. |
| `maxStreamBufferItems` | `64` | Elementos pendientes de consumo por stream. |
| `maxStreamBufferBytes` | `1048576` | Bytes pendientes de consumo por stream. |
| `maxJsonDepth` | `64` | Profundidad de la estructura JSON. |
| `maxJsonNodes` | `100000` | Nodos recorridos al validar la estructura JSON. |

Los límites son enteros finitos. `maxBufferedAmount` es un umbral de admisión: una trama admitida puede elevar el buffer por encima de él hasta su propio tamaño máximo. La cola limita además su número de entradas.

Una operación que supera su capacidad puede fallar con `LimitError`. Cuando el buffer de escritura no drena dentro de `sendTimeoutMs`, falla el transporte; las operaciones pendientes se rechazan y se aplica la política de reconexión.

Eventos y callbacks RPC comparten `maxConcurrentHandlers`. Un callback que ignore la cancelación conserva su plaza hasta terminar realmente. Si no queda capacidad, los eventos excedentes se descartan con un aviso en `onError` y las invocaciones del servidor reciben `busy`.

Hay un máximo de 1024 registros entre eventos, métodos y observadores, además de un máximo de 1024 observadores asíncronos sin finalizar. Desuscribir un observador libera su registro, pero su trabajo pendiente conserva su plaza hasta terminar.

### Transporte y política de reintentos

| Opción | Predeterminado | Uso |
|---|---|---|
| `protocols` | `[]` | Subprotocolos WebSocket que el endpoint debe negociar. |
| `webSocketFactory` | WebSocket nativo | Función síncrona `(url, protocols) => socket`. |
| `reconnect.enabled` | `true` | Recuperación automática del transporte. |
| `reconnect.maxAttempts` | `10` | Reintentos por fallos consecutivos. |
| `reconnect.initialDelayMs` | `500` | Espera inicial. |
| `reconnect.maxDelayMs` | `30000` | Espera máxima. |
| `reconnect.factor` | `2` | Factor exponencial, como mínimo `1`. |
| `reconnect.jitter` | `0.2` | Variación aleatoria entre `0` y `1`. |

`maxAttempts` e `initialDelayMs` admiten `0`; los demás valores deben respetar los rangos del constructor y `maxDelayMs` no puede ser menor que `initialDelayMs`. Las opciones desconocidas o de tipo incorrecto provocan `TypeError`.

Si necesitas adaptar el transporte, devuelve un objeto compatible con `WebSocketLike` de las declaraciones del paquete:

```javascript
const client = new RealtimeClient("/realtime/math", {
    webSocketFactory: (url, protocols) => new WebSocket(url, protocols),
});
```

Este ejemplo reproduce la fábrica predeterminada. Una fábrica asíncrona corresponde a la **URL**, no a `webSocketFactory`. El transporte debe proporcionar estado, `bufferedAmount`, listeners y operaciones `send`/`close`.

`protocols` no selecciona JSON/MessagePack ni añade autenticación. Este paquete procesa JSON y el WebSocket del navegador no permite añadir encabezados HTTP arbitrarios. Usa `wss:` desde HTTPS y establece autenticación, origen permitido y autorización en el servidor.

## Resolver problemas habituales

| Síntoma | Qué revisar |
|---|---|
| El navegador no resuelve el nombre del paquete. | Usa un empaquetador o importa el módulo servido con `<script type="module">`. |
| `not_connected` al invocar. | Espera `connect()` y gestiona pérdidas posteriores; no hay cola offline. |
| `method_not_found`. | Comprueba la URL del hub, `@remote` y el alias público del método. |
| `invalid_arguments` o `validation_error`. | Revisa `args`/`kwargs`, nombres, tipos y schema del método. |
| Un evento parece no tener `author` o `text`. | El callback recibe `[message]`, no directamente `message`. |
| Un stream deja de producir por capacidad. | Consume sin acumular lecturas; revisa sus límites y cancela cuando ya no lo necesites. |
| El diálogo o callback sigue activo tras un timeout remoto. | Respeta su `signal` y configura el plazo local; el timeout del servidor no se propaga como cancelación de UI. |
| La conexión se restablece sin mensajes anteriores. | Recupera el estado desde tu aplicación; el cliente no implementa historial ni replay. |
| `ProtocolError` al conectar. | Verifica que la ruta sea `Route.hub` JSON y que el proxy preserve WebSocket. |

El [chat completo](/es/realtime/chat) combina eventos, confirmación de envíos y estado de interfaz. [Protocolo y streams](/es/realtime/protocol-and-streaming) detalla los mensajes, mientras [grupos y despliegue](/es/realtime/groups-and-deployment) explica el alcance por worker y los límites del servidor.
