---
title: "Schemas en HTTP, MCP y Realtime"
description: "Ejecuta ejemplos completos de HTTP, MCP, Realtime y WebSocket respetando los límites de validación de entrada y salida de cada adaptador."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Un schema describe datos, no un transporte. Cada adaptador decide de dónde obtiene la entrada, qué comprueba y cómo presenta los fallos al cliente. Una anotación en una llamada Python directa no activa esos adaptadores.

## Un contrato compartido

Utiliza la [aplicación actual](/es/validation#validation-demo) con Orionis. Los ejemplos usan direcciones ficticias y no necesitan cuentas ni base de datos. Crea los directorios indicados si faltan y conserva los registros de rutas existentes.

Guarda `app/http/schemas/contact_schema.py`:

```python
"""Define a contact contract shared by several transport adapters."""

from orionis.schemas import Schema
from orionis.schemas.constraints import Email
from orionis.schemas.fields import Field


class ContactSchema(Schema, forbid_unknown_fields=True):
    """Require a valid email without creating or authenticating an account."""

    email: Field[str, Email(message="Use a valid email address.")]
```

`{"email":"ada@example.com"}` pasa; `{"email":"invalid"}` falla en `Email`. La ubicación sigue la convención HTTP, pero la clase también se puede importar desde herramientas, hubs y servicios.

<a id="qué-integra-cada-punto-de-entrada"></a>

## Qué integra cada entrada

| Contexto | Entrada | Límite de salida y errores |
| --- | --- | --- |
| Acción/función HTTP | Cuerpo de `Request.data()`, validado automáticamente para un parámetro Schema concreto. | Se valida el Schema devuelto directamente; entrada inválida `422` JSON o redirección WEB, salida inválida `500`. |
| Herramienta MCP | Contrato declarado en `Tool`, desde `arguments` de la llamada JSON-RPC. | Se valida la salida estructurada declarada, incluso resultados de streams; errores MCP con `isError`, no respuestas HTTP de errores por campo. |
| Realtime `@remote` | `args`/`kwargs` del cliente, conversión estricta y reglas de Schema anidados. | Se serializa sin validación automática de schema de salida; los fallos tienen código del protocolo. |
| WebSocket simple | El handler recibe el mensaje y valida explícitamente. | `sendJson(schema)` serializa; el handler define la estructura de error. |
| Comando/servicio/job | El llamador obtiene los datos y espera al validador explícitamente. | El consumidor controla persistencia, salida y errores. |

Estas rutas de validación respetan `Coerce()` donde se declara. No vuelve permisivos campos ajenos ni hace que cualquier anotación lea una petición HTTP. [Coerción](/es/validation/declaring-schemas#field-coercion) · [Errores y paths](/es/validation/validation-and-errors).

## HTTP: funciones y controladores

Añade esta función completa y su registro a `routes/api.py`:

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

Como comprobación opcional, usa el servidor, origen y credenciales actuales de la aplicación. Envía JSON por POST a `/api/validation/contacts` con `Content-Type: application/json` y `Accept: application/json`. Un email válido devuelve el contacto con `200`; uno inválido devuelve `422` con `errors.email` y código `email`. Un email en query string no sustituye al cuerpo.

En un controlador usa la misma anotación en una acción y regístrala como `[ControllerClass, "method"]`. El [capítulo HTTP completo](/es/validation/controllers-and-http) incluye cliente de biblioteca estándar, módulos de controlador, comprobación de salidas y formulario con CSRF.

```python
from app.http.schemas.contact_schema import ContactSchema
from orionis.schemas.validator import Schema as Validator

payload = await request.data()
contact = await Validator.validate(payload, ContactSchema)
print(contact.toDict().keys())
```

<a id="mcp-input-y-output-de-un-tool"></a>

## MCP: entrada y salida de herramientas

Guarda este módulo completo en `app/mcp/servers/contact_server.py`:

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

`Tool[ContactSchema, ContactSchema]` declara ambos contratos. `handle` recibe `arguments` validado, no todo el envelope JSON-RPC. La anotación de retorno no sustituye el contrato de salida declarado. La salida estructurada utiliza `McpResponse.structured(...)`; devolver un Schema sin envolver no es la API de respuesta de esta herramienta.

Para exponer el servidor, añade a `routes/ai.py`:

```python
"""Register contact demonstrations in the application's AI route file."""

from app.mcp.servers.contact_server import ContactServer
from orionis.support.facades import Mcp


Mcp.local("contacts", ContactServer)
Mcp.web("/mcp/validation", ContactServer)
```

Conserva `ai="routes/ai.py"` en la llamada existente a `app.withRouting(...)`. La política de registro/autorización MCP es independiente de validar schemas. Protege el despliegue de datos reales; el ejemplo local solo muestra entrada ficticia. Consulta [transportes MCP](/es/mcp/stdio-and-configuration) antes de conectar un cliente externo.

En `bootstrap/app.py` conserva las rutas actuales e incluye el archivo de rutas de IA antes de crear la aplicación.

```python
app.withRouting(api="routes/api.py", ai="routes/ai.py")
```

### Ejecutar una comprobación MCP nativa sin sockets

Guarda `app/console/commands/docs_try_validation_mcp_command.py`. Este cliente usa dispatcher real, serialización del protocolo y un scope por llamada. No prueba un proxy de red ni un proceso STDIO:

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

Ejecuta el comando nativo desde la raíz. `McpTestClient` usa el contenedor de la aplicación inyectada y no abre otro listener ni arranca otra aplicación.

| Fallo | Resultado de herramienta |
| --- | --- |
| Entrada inválida | `isError: true`, texto `Invalid tool arguments`; no ejecuta el handler. |
| Salida estructurada declarada inválida | `isError: true`, texto `Tool execution failed`. |

En una herramienta streaming, el dispatcher comprueba los resultados estructurados al normalizar el stream. Declarar `AsyncIterator[...]` no convierte cualquier contenido emitido en contenido de confianza ni hace finito todo stream. El ejemplo emite una vez y el test consume ese intercambio finito. Fallos de transporte/protocolo y rechazo de acceso tienen su propio tratamiento JSON-RPC.

<a id="colecciones-y-otros-tipos-de-mcp"></a>

### Colecciones y otros tipos MCP

La conversión MCP actual también recorre reglas Orionis dentro de colecciones admitidas, contratos nullable y wrappers `msgspec.Struct` ordinarios. **No** se limita a una clase Schema raíz. Por ejemplo, una salida declarada `list[ContactSchema]` sigue comprobando las reglas email de sus hijos. Usa un Schema objeto con `contacts: list[ContactSchema]` cuando facilite el contrato al cliente. Las declaraciones de entrada deben satisfacer los requisitos de forma de objeto del compilador de herramientas.

Los prompts usan argumentos de texto `PromptArgument` y los recursos variables de URI. No enlazan automáticamente un Schema de entrada de herramienta. Valida explícitamente sus datos de aplicación cuando proceda. Serializar un schema como contenido de recurso/prompt no crea un contrato automático de salida tipada de herramienta.

<a id="realtime-parámetros-tipados-de-un-hub"></a>

## Realtime: parámetros tipados del hub

Guarda `app/realtime/hubs/contact_hub.py`:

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

`@remote` expone el método. `payload` se convierte desde `args`/`kwargs` del cliente, incluidas reglas y coerción marcada; no viene de `Request.data()`. Los servicios del contenedor se resuelven aparte de los datos del cliente. Argumentos ausentes/duplicados/desconocidos son `invalid_arguments`; datos tipados o reglas rechazados son `validation_error`.

El método valida expresamente su resultado: Realtime serializa el Schema devuelto pero no lo valida automáticamente por `-> ContactSchema`. Permisos de invocación y acceso a registros siguen siendo políticas de la aplicación, independientes de que la entrada sea válida.

## WebSocket: validar el mensaje explícitamente

Añade este contenido completo a `routes/websocket.py`. Registra el hub y un handler WebSocket simple:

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

Conserva `websocket="routes/websocket.py"` en bootstrap. El handler simple controla aceptación, lectura JSON, validación, envío y cierre. Su diccionario de errores lo **define la aplicación**; no es una respuesta automática de error HTTP. `sendJson(payload)` serializa el objeto ya validado y no lo valida por sí mismo.

### Probar ambos límites WebSocket en el navegador

Añade a `routes/web.py`:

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

Crea `resources/views/validation/transports.html`. La página usa la API WebSocket del navegador; no requiere paquete Node.js ni bundler:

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

Como comprobación opcional de navegador, abre `/validation/transports` en el servidor y origen actuales, con el prefijo que declare el grupo de rutas existente, y pulsa cada botón. `http://127.0.0.1:8000` es solo un origen de muestra, no un listener o puerto obligatorio:

| Botón | Resultado mostrado |
| --- | --- |
| Realtime valid | `completion` con `result: {"email":"ada@example.com"}`. |
| Realtime invalid | `completion` con `error: {"code":"validation_error","message":"Invocation failed"}`. |
| WebSocket valid | `{"email":"ada@example.com"}`. |
| WebSocket invalid | `errors.email` de aplicación con `rule: "email"`. |

Cada botón abre y cierra una conexión separada. Realtime espera `ready` antes de enviar `invoke`; el handler simple recibe directamente el objeto contacto. Ninguno es un formulario HTTP ni utiliza `422` HTTP para informar errores de campos de una invocación. Consulta el [protocolo Realtime](/es/realtime/protocol-and-streaming) para cancelación, streams, servicios y el cliente JavaScript mantenido.

## Servicios y otros adaptadores asíncronos

En un servicio, comando o job asíncrono, obtén los datos decodificados explícitamente y ejecuta `await Validator.validate(data, ContactSchema)`, importando el mismo alias desde `orionis.schemas.validator`. Una llamada directa necesita sus argumentos; anotar un parámetro de comando como Schema no enlaza automáticamente opciones CLI o estado del job.

Los jobs persistentes serializan estado primitivo/colecciones admitidos, no instancias Schema arbitrarias. Conserva datos compatibles con ese serializador y valida en el límite previsto. Espera la operación con `await` dentro de la acción asíncrona actual; el runtime nativo administra el event loop.
