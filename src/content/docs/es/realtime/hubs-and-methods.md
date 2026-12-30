---
title: "Hubs, rutas y métodos remotos"
description: "Crea hubs Realtime con rutas WebSocket, argumentos tipados, schemas, inyección de dependencias y un ciclo de vida explícito."
editUrl: true
lastUpdated: false
---

Un **Hub** agrupa operaciones que el navegador puede invocar y eventos que el servidor puede enviar a los clientes. Orionis Realtime utiliza WebSocket como transporte y añade su propio protocolo, correlación de resultados, grupos y streams.

La clase hereda de `Hub`. Solo los métodos de instancia marcados con `@remote` se exponen al cliente; un método público sin el decorador permanece interno.

## Generar un hub con el CLI

Implementa la operación en un hub de tu aplicación. Si necesitas una clase nueva y su archivo de destino está libre, el generador siguiente es opcional; un hub existente solo necesita el método correspondiente y su registro de ruta.

```bash
uv run orionis make:realtime-hub chat
```

El único argumento es `name`, obligatorio. Con `chat` y las rutas predeterminadas se crea `app/realtime/hubs/chat_hub.py`, con este contenido exacto:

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

`ChatHub` hereda de `Hub`. Su única operación remota es `echo`: recibe un `str` validado y devuelve el mismo texto en una `completion`. La aceptación y el ciclo de conexión corresponden al runtime Realtime.

El generador crea los directorios que falten. Si el archivo ya existe, informa un error y lo conserva. Consulta las opciones disponibles con `uv run orionis make:realtime-hub --help`. El capítulo de [rutas y ciclo de vida](/es/realtime/routing-and-lifecycle) detalla nombres, subdirectorios y rutas de salida configurables.

Llamar `chat` al componente no genera un chat completo: el stub no añade salas, difusión ni historial. El [chat con salas](/es/realtime/chat) amplía esta clase para implementar esas operaciones.

### Registrar la clase generada

Generar el archivo no publica un endpoint ni inicia conexiones. Añade el registro a `routes/websocket.py`:

```python
from app.realtime.hubs.chat_hub import ChatHub
from orionis.support.facades import Route

Route.hub("/realtime/echo", ChatHub).name("realtime.echo")
```

Se registra la **clase**, sin construir una instancia. La URL `/realtime/echo` permite probar el stub sin utilizar la ruta del chat completo.

Incluye el archivo en la llamada existente `app.withRouting(websocket="routes/websocket.py", ...)` de `bootstrap/app.py`, antes de `app.create()`. Conserva sus demás argumentos. [Rutas y ciclo de vida](/es/realtime/routing-and-lifecycle) explica los archivos, prefijos, parámetros y middleware de conexión.

| Argumento de `Route.hub` | Uso |
|---|---|
| `path` | URL WebSocket, con los convertidores habituales del router. |
| `hub` | Clase que hereda de `Hub`. |
| `protocol` | Argumento opcional y solo por nombre: `"json"` por defecto o `"msgpack"` para MessagePack binario. |

El protocolo se fija para toda la ruta; no se negocia por mensaje ni equivale al argumento `protocols` del constructor WebSocket del navegador. Orionis prepara los métodos del hub al cargar los handlers del kernel.

Con el servidor iniciado, conecta un cliente a `/realtime/echo`. Después de recibir `ready`, envía:

```json
{"type":"invoke","id":"echo-1","target":"echo","args":["Hola"]}
```

El resultado es:

```json
{"type":"completion","id":"echo-1","result":"Hola"}
```

La [guía del cliente de JavaScript y TypeScript](/es/realtime/javascript-client) muestra cómo esperar `ready` y correlacionar la respuesta.

Incluye una sola vez el archivo de WebSocket en el registro actual de bootstrap/app.py. Conserva tus demás archivos de rutas.

```python
app.withRouting(
    web="routes/web.py",
    api="routes/api.py",
    websocket="routes/websocket.py",
)
app.create()
```

### Personalizar un hub: aliases y valores predeterminados

Para reproducir el siguiente ejemplo, genera otro componente:

```bash
uv run orionis make:realtime-hub math
```

Utiliza la clase completa siguiente en un `math_hub.py` nuevo y aún sin uso, o integra su operación `add()` en un hub existente de la aplicación. Conserva los métodos actuales y ajusta el registro si eliges otra clase.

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

Añade su ruta a `routes/websocket.py`:

```python
from app.realtime.hubs.math_hub import MathHub
from orionis.support.facades import Route

Route.hub("/realtime/math", MathHub).name("realtime.math")
```

Aquí el nombre remoto es `sum` y el nombre Python es `add`. Tras recibir `ready`, el cliente envía:

```json
{"type":"invoke","id":"sum-1","target":"sum","args":[3]}
```

La respuesta es `{"type":"completion","id":"sum-1","result":5}`: `second` conserva su valor predeterminado. Los ejemplos posteriores del cliente utilizan este `MathHub`.

## Argumentos y valores permitidos

Anota todos los parámetros remotos. Orionis separa los datos enviados por el cliente de los servicios del contenedor.

Se admiten métodos de instancia síncronos y asíncronos. El trabajo síncrono se ejecuta en el event loop, por lo que las operaciones bloqueantes deben delegarse a un servicio o executor apropiado. Los datos admiten tipos compatibles con `msgspec`: escalares como `str`, `int`, `float` y `bool`; colecciones tipadas; enums; schemas/estructuras; y otros tipos soportados como fechas, `UUID` o `Decimal`. La conversión y validación ocurren antes del método. No se lee un body HTTP para resolver la invocación.

Los tipos son estrictos por defecto. Utiliza metadata `Coerce()` explícita en el campo o parámetro que necesite conversión. También se validan los valores predeterminados. Una anotación nullable necesita un argumento salvo que tenga un valor predeterminado. Los valores predeterminados hacen opcional un argumento. Los parámetros después de `*` solo pueden enviarse mediante `kwargs`.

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

Con `Route.hub("/realtime/search", SearchHub)`, una llamada válida es:

```json
{"type":"invoke","id":"search-1","target":"search","args":["Orionis"],"kwargs":{"limit":5}}
```

No se permite repetir un argumento en `args` y `kwargs`, omitir uno obligatorio ni enviar nombres desconocidos. Los errores de vinculación producen `invalid_arguments`; los tipos o reglas inválidos producen `validation_error`.

## Validación con schemas

Usa schemas para validar un objeto completo, incluidas sus reglas asíncronas. Guarda, por ejemplo, `app/realtime/profile_hub.py`:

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

Tras registrar `Route.hub("/realtime/profile", ProfileHub)`, el objeto se envía dentro de `args`:

```json
{"type":"invoke","id":"profile-1","target":"preview","args":[{"display_name":"Ada"}]}
```

Orionis convierte los datos y ejecuta también las reglas de los schemas anidados. Un fallo termina la invocación con `validation_error`; no genera el JSON HTTP 422 ni la página HTML de excepciones. El mensaje público se sanea y no incluye el detalle de cada campo. Consulta [Validación](/es/validation) para crear reglas propias.

## Inyección de dependencias

Orionis admite inyección en el **constructor del hub** y en los **métodos `@remote`**. Usa el constructor para una dependencia que utilizan varias operaciones; un parámetro del método permite declarar una dependencia que necesita esa acción.

Primero crea un servicio concreto en `app/services/message_formatter.py`:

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

Este servicio se puede construir sin configuración adicional: no tiene dependencias obligatorias que debas registrar. Los contratos abstractos requieren un binding a una implementación en el contenedor.

### Constructor y métodos remotos

Guarda el siguiente hub en `app/realtime/hubs/preview_hub.py`. Las dos acciones muestran las formas de inyección por separado:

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

En `__init__()`, Orionis resuelve `MessageFormatter` y lo entrega al construir el hub. `preview()` utiliza esa dependencia guardada en `self._formatter`; su slot permite almacenar el atributo en esta subclase.

En `previewOnce()`, Orionis identifica `text: str` como un dato del cliente y `formatter: MessageFormatter` como un servicio. Convierte y valida el texto, resuelve el servicio desde el contenedor y ejecuta el método con ambos argumentos. No necesitas instanciar ni pasar el servicio al registrar la ruta.

Añade en `routes/websocket.py`:

```python
from app.realtime.hubs.preview_hub import PreviewHub
from orionis.support.facades import Route

Route.hub("/realtime/preview", PreviewHub)
```

Tras [instalar el cliente desde npm](/es/realtime/javascript-client#instalar-desde-npm), prueba los dos métodos desde un módulo del navegador. Ambas llamadas envían únicamente el texto.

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

El servidor inyecta `formatter`. Enviarlo mediante `args` o `kwargs` produce `invalid_arguments`. En el [contrato de TypeScript](/es/realtime/javascript-client#usar-typescript), incluye solo `text` en la tupla de argumentos de cada método. Ambas llamadas devuelven una cadena.

### Instancias, contexto y hooks

El runtime construye un hub nuevo para cada invocación. La duración y reutilización de sus servicios dependen de sus bindings: una clase concreta sin registro se autoconstruye, pero no se garantiza que la inyección del constructor y la del método reciban el mismo objeto. Un binding `scoped` comparte una instancia dentro del scope de esa invocación; otra invocación tiene un scope independiente.

`WebSocket` y `HubContext` también pueden inyectarse por tipo en constructores y métodos remotos. Ya están registrados en el scope activo. En cambio, `self.context`, `self.clients` y `self.groups` se asignan **después** de ejecutar el constructor: utiliza esos atributos dentro de los métodos y hooks, no desde `__init__()`.

Los hooks `onConnect(self)` y `onDisconnect(self, code, reason)` se llaman directamente con sus argumentos de ciclo de vida; no reciben dependencias adicionales por parámetros. Si necesitan un servicio, inyéctalo en el constructor y úsalo desde el atributo correspondiente. Cada hook recibe una instancia nueva del hub; un atributo guardado en `onConnect()` no se conserva automáticamente para las invocaciones o `onDisconnect()`.

Mantén las clases de las anotaciones importadas y disponibles al cargar el módulo: Orionis las resuelve durante la compilación. Importarlas exclusivamente dentro de `TYPE_CHECKING` puede impedirlo.

Se rechazan parámetros sin anotación, posicionales exclusivos, `*args`, `**kwargs` y uniones ambiguas entre datos y servicios. Los métodos remotos deben ser métodos de instancia ordinarios, no `staticmethod`, `classmethod` ni propiedades. Nombres y aliases deben ser identificadores Python públicos de hasta 128 caracteres, sin comenzar con `_` ni duplicarse.

## Contexto y parámetros de ruta

| Atributo | Contenido |
|---|---|
| `self.context.connection_id` | Identificador generado para esa conexión. Cambia al reconectar. |
| `self.context.socket` | Objeto `WebSocket` de la conexión. |
| `self.context.user` | La identidad `IAuthenticatable` al abrir la conexión, o `None` para un invitado. |
| `self.clients` | `HubClients` selecciona los destinatarios de eventos o invocaciones. |
| `self.groups` | `HubGroups` ofrece las operaciones `join` y `leave` de la conexión actual. |

Una ruta `Route.hub("/realtime/projects/{project_id:int}", ProjectHub)` permite consultar el parámetro así:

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

`project_id` ya es `int`. No se inyecta automáticamente como argumento remoto: declarar `current(self, project_id: int)` lo convertiría en un dato de la invocación del cliente.

El handshake WebSocket no aplica automáticamente las capas HTTP de sesión, CSRF o resolución de identidad. Para usuarios autenticados configura middleware WebSocket que resuelva y autorice el acceso. Compartir cookies o usar `@remote` no autentica por sí mismo; los grupos tampoco sustituyen permisos.

## Ciclo de vida e instancias

Orionis crea una instancia para `onConnect()`, una nueva para **cada invocación** y otra para `onDisconnect()`. No guardes estado compartido entre llamadas en atributos del hub. Usa `self.context.socket.state` para datos de la conexión y servicios/almacenamiento para datos persistentes.

```mermaid
flowchart TD
    A["Handshake validado y ruta Hub resuelta"] --> B["Registrar conexión en su scope activo"]
    B --> C["Nueva instancia: onConnect()"]
    C --> D{"¿La conexión sigue abierta?"}
    D -- No --> K["Cancelar y liberar trabajo de la conexión"]
    D -- Sí --> E["Aceptar si hace falta y enviar ready"]
    E --> F["Leer mensajes del protocolo"]
    F --> G["invoke: programar tarea independiente"]
    G --> F
    G --> H["Tarea: abrir nuevo scope"]
    H --> P["Convertir argumentos, validar schemas y resolver servicios"]
    P --> Q["Construir nueva instancia de hub"]
    Q --> I["Ejecutar método y enviar elementos del stream si existen"]
    I --> O["Liberar scope y enviar terminación"]
    F --> J["Desconexión, cierre o fallo"]
    J --> K
    K --> L["Retirar conexión y membresías de grupos"]
    L --> M["Nueva instancia: onDisconnect(code, reason)"]
    M --> N["Cerrar socket y liberar scope"]
```

`onConnect()` se ejecuta antes de `ready`. Puede incorporar la conexión a grupos o rechazar el handshake con `await self.context.socket.reject(403)`. El runtime acepta después si la aceptación sigue pendiente. Los destinatarios de eventos solo incluyen conexiones listas. Utiliza el hook para preparar el estado de conexión y espera resultados del llamador desde un método remoto posterior a readiness. Limita la inicialización externa con su propio plazo, ya que `invocation_timeout` gobierna las invocaciones remotas.

`onDisconnect(code, reason)` corre después de retirar la conexión del registro y sus grupos. Tiene un límite de cinco segundos; sus fallos se registran sin impedir el intento de cierre. Úsalo para liberar recursos propios de forma idempotente, sin enviar un último evento al cliente desconectado.

Las invocaciones pueden ejecutarse concurrentemente, cada una con su scope y una copia del contexto de autenticación de la conexión. No presupongas que terminan en orden de llegada.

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

## Respuestas y errores de negocio

Un método devuelve datos serializables por el protocolo. Un schema/estructura compatible, escalar, colección o `None` viaja en `completion`. Un iterable asíncrono produce un stream. El runtime Realtime codifica el valor real. Valida expresamente la salida con el validador de schemas cuando sus campos deban satisfacer reglas de salida. La anotación de retorno permite identificar streams declarados.

Para un rechazo de negocio:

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

Con `Route.hub("/realtime/orders", OrderHub)`, cancelar `42` devuelve código `order_closed`. El runtime conserva el código y sustituye el texto por `"Invocation failed"`; no transmite automáticamente el mensaje de `RPCError` ni el traceback. El cliente puede traducir los códigos a mensajes propios. Los fallos inesperados producen `internal_error`. Consulta la [referencia del protocolo](/es/realtime/protocol-and-streaming) para los demás códigos.
