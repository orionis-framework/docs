---
title: "Herramientas MCP"
description: "Genera tools con schemas, salida tipada, inyección, hooks de acceso y respuestas de error comprobadas por el dispatcher."
editUrl: true
lastUpdated: false
---

Una herramienta MCP expone una operación de tu aplicación con argumentos definidos por un contrato. El cliente descubre su nombre, descripción y JSON Schema mediante `tools/list`, y la ejecuta con `tools/call`. Una herramienta puede consultar datos o realizar acciones: el efecto depende de tu implementación y de sus comprobaciones de acceso.

## Generar una herramienta

Implementa la operación en una herramienta del servidor existente de la aplicación. El generador siguiente es opcional cuando necesitas un módulo nuevo; omítelo para un componente que ya existe.

```bash
uv run orionis make:mcp-tool echo
```

El argumento obligatorio es `name`; `-h`/`--help` muestra la ayuda. Se crea `app/mcp/tools/echo_tool.py`, con `EchoToolInput` y `EchoTool`. No hay opciones adicionales del generador. El módulo generado tiene esta estructura, con su documentación completada:

```python
from orionis.mcp import McpResponse, Tool
from orionis.schemas import Schema


class EchoToolInput(Schema):
    """Declare the client-controlled echo message."""

    message: str


class EchoTool(Tool[EchoToolInput]):
    """Describe the work performed by this tool."""

    description = "Echo the provided message."
    input = EchoToolInput

    async def handle(self, payload: EchoToolInput) -> McpResponse:
        """
        Process the validated input message.

        Parameters
        ----------
        payload : EchoToolInput
            Validated arguments supplied by the MCP client.

        Returns
        -------
        McpResponse
            Text response containing the input message.
        """
        return McpResponse.text(payload.message)
```

`EchoToolInput` declara los argumentos controlados por el cliente. `input` identifica el contrato, que también aparece en `Tool[EchoToolInput]`. `handle()` recibe el payload ya validado y devuelve un `McpResponse`. La salida del stub es texto, sin contrato de salida tipada.

Se admiten nombres anidados como `support/find_ticket`; consulta las [reglas de generación y sobrescritura](/es/mcp/servers-and-routes#crear-la-declaración-del-servidor). Crear un archivo no publica la herramienta: añade su clase a `Server.tools`.

## Definir un contrato de entrada y salida

En `app/mcp/tools/greet_tool.py`, este ejemplo completo devuelve una salida tipada `str`:

```python
from orionis.mcp import McpResponse, Tool, ToolAnnotations
from orionis.schemas import Schema


class GreetInput(Schema):
    """Declare the name supplied by the MCP client."""

    name: str


class GreetTool(Tool[GreetInput, str]):
    """Return a typed greeting for a supplied name."""

    name = "greet"
    title = "Greet a user"
    description = "Return a friendly greeting for the supplied name."
    annotations = ToolAnnotations(
        read_only=True,
        destructive=False,
        idempotent=True,
        open_world=False,
    )

    async def handle(self, payload: GreetInput) -> McpResponse:
        """
        Return the validated greeting as structured content.

        Parameters
        ----------
        payload : GreetInput
            Validated arguments supplied by the MCP client.

        Returns
        -------
        McpResponse
            Typed greeting response.
        """
        if not payload.name.strip():
            return McpResponse.error("Provide a nonempty name.")
        return McpResponse.structured(f"Hello, {payload.name}!")
```

Registra `GreetTool` en la tupla `tools` de tu servidor. El [servidor de ejemplo](/es/mcp/servers-and-routes#primera-aplicación-mcp-completa) incluye ese registro y el endpoint HTTP.

| Declaración | Efecto |
| --- | --- |
| `Tool[Input]` | Declara entrada validada; no exige una salida estructurada tipada. |
| `Tool[Input, Output]` | Declara entrada y salida. Las llamadas exitosas deben aportar `structuredContent` compatible. |
| `input = Input` / `output = Output` | Forma explícita de declarar los contratos. Los atributos no nulos prevalecen sobre los genéricos. |
| `Tool` sin entrada | Solo admite un objeto de argumentos vacío; el handler no recibe payload. |

El contrato de entrada debe ser una clase `Schema` o `msgspec.Struct` que codifique un objeto JSON. Un `dict`, una lista o un struct configurado para codificar arrays no son declaraciones de entrada admitidas. La salida puede declarar otros tipos compatibles, como el `str` del ejemplo.

La entrada se procesa con los schemas nativos y las [reglas de validación](/es/validation), incluidas las reglas asíncronas y los schemas anidados. La coerción requiere `Coerce()` en el campo correspondiente; anotar `int` no permite automáticamente un string numérico. Por defecto los schemas ignoran campos desconocidos; declara `class GreetInput(Schema, forbid_unknown_fields=True)` si quieres rechazarlos. Los campos del cliente nunca se expanden como argumentos de inyección.

Un handler puede ser síncrono o `async`; utiliza `async` cuando espere servicios asíncronos. Ambos se ejecutan en el event loop de la llamada: Orionis no traslada automáticamente un handler síncrono a un thread. Evita operaciones bloqueantes o utiliza un servicio que gestione expresamente ese trabajo.

### Respuestas estructuradas

`McpResponse.structured(value)` incluye el valor JSON en `structuredContent` y su representación JSON como texto en `content`. Puede ser un string, un objeto, una lista u otro valor JSON permitido. Para devolver un objeto con un contrato de salida:

```python
from orionis.mcp import McpResponse, Tool
from orionis.schemas import Schema


class SummaryInput(Schema):
    """Declare the numeric values to summarize."""

    values: list[float]


class SummaryOutput(Schema):
    """Describe the validated summary result."""

    count: int
    total: float


class SummaryTool(Tool[SummaryInput, SummaryOutput]):
    """Summarize the supplied numeric values."""

    name = "summarize"

    async def handle(self, payload: SummaryInput) -> McpResponse:
        """
        Return the count and total of the supplied values.

        Parameters
        ----------
        payload : SummaryInput
            Validated arguments supplied by the MCP client.

        Returns
        -------
        McpResponse
            Validated structured summary.
        """
        return McpResponse.structured(
            {
                "count": len(payload.values),
                "total": sum(payload.values, 0.0),
            }
        )
```

Una llamada con `{"values": [2.5, 3.5]}` devuelve `{"count": 2, "total": 6.0}` como contenido estructurado. El dispatcher valida esa salida antes de serializarla. Anotar el retorno como `McpResponse` no convierte un `dict` devuelto directamente en una respuesta: devuelve el objeto de respuesta explícito. Si declaras salida tipada, una respuesta exitosa de solo texto no cumple ese contrato.

Los handlers ordinarios devuelven `McpResponse` o una lista/tupla de esos objetos; las respuestas completas del protocolo también se admiten cuando cumplen el método y sus validaciones. Solo puede haber un resultado estructurado entre los contenidos. Consulta [respuestas y contenido](/es/mcp/responses-and-content) para imágenes, audio, enlaces, metadata y progreso.

## Servicios en el constructor y en el método

El dispatcher construye herramientas mediante el contenedor de la aplicación actual y resuelve las dependencias de `handle()` por separado. Este conjunto completo ilustra inyección en constructor y método. Integra los servicios y métodos en tus componentes, conservando el resto del servidor publicado; su `DemoServer` mínimo es una declaración alternativa de ejemplo, no un reemplazo del archivo de servidor de la aplicación.

```python
from orionis.mcp import (
    McpResponse,
    Prompt,
    PromptArgument,
    Resource,
    Server,
    Tool,
)
from orionis.schemas import Schema


class GreetingService:
    """Build greetings independently of the MCP transport."""

    def greet(self, name: str) -> str:
        """
        Build a greeting for the supplied name.

        Parameters
        ----------
        name : str
            Name supplied by the client or extracted from the resource URI.

        Returns
        -------
        str
            Greeting text.
        """
        return f"Hello, {name}!"


class NameFormatter:
    """Normalize names before constructing greetings."""

    def normalize(self, name: str) -> str:
        """
        Remove surrounding whitespace from a name.

        Parameters
        ----------
        name : str
            Name supplied by the client or extracted from the resource URI.

        Returns
        -------
        str
            Normalized name.
        """
        return name.strip()


class GreetInput(Schema):
    """Declare the name supplied by the MCP client."""

    name: str


class GreetTool(Tool[GreetInput, str]):
    """Return a typed greeting for a supplied name."""

    name = "greet"
    description = "Return a greeting."

    def __init__(self, greetings: GreetingService) -> None:
        """
        Store the injected greeting service.

        Parameters
        ----------
        greetings : GreetingService
            Service used to construct greetings.

        Returns
        -------
        None
            Retain the service for this component instance.
        """
        self.greetings = greetings

    async def handle(
        self,
        payload: GreetInput,
        names: NameFormatter,
    ) -> McpResponse:
        """
        Return the validated greeting as structured content.

        Parameters
        ----------
        payload : GreetInput
            Validated arguments supplied by the MCP client.
        names : NameFormatter
            Service used to normalize the supplied name.

        Returns
        -------
        McpResponse
            Typed greeting response.
        """
        name = names.normalize(payload.name)
        return McpResponse.structured(self.greetings.greet(name))


class GreetingResource(Resource):
    """Read a greeting from a declared URI template."""

    name = "greeting"
    uri_template = "demo://greetings/{name}"
    mime_type = "text/plain"

    def __init__(self, greetings: GreetingService) -> None:
        """
        Store the injected greeting service.

        Parameters
        ----------
        greetings : GreetingService
            Service used to construct greetings.

        Returns
        -------
        None
            Retain the service for this component instance.
        """
        self.greetings = greetings

    def handle(self, name: str, names: NameFormatter) -> McpResponse:
        """
        Read a greeting for the requested name.

        Parameters
        ----------
        name : str
            Name supplied by the client or extracted from the resource URI.
        names : NameFormatter
            Service used to normalize the supplied name.

        Returns
        -------
        McpResponse
            Text resource for the requested URI.
        """
        return McpResponse.text(self.greetings.greet(names.normalize(name)))


class GreetingPrompt(Prompt):
    """Build reusable greeting messages."""

    name = "greeting"
    arguments = (PromptArgument(name="name", required=True),)

    def __init__(self, greetings: GreetingService) -> None:
        """
        Store the injected greeting service.

        Parameters
        ----------
        greetings : GreetingService
            Service used to construct greetings.

        Returns
        -------
        None
            Retain the service for this component instance.
        """
        self.greetings = greetings

    async def handle(self, name: str, names: NameFormatter) -> McpResponse:
        """
        Build a user message from the normalized greeting.

        Parameters
        ----------
        name : str
            Name supplied by the client or extracted from the resource URI.
        names : NameFormatter
            Service used to normalize the supplied name.

        Returns
        -------
        McpResponse
            User message containing the greeting.
        """
        greeting = self.greetings.greet(names.normalize(name))
        return McpResponse.text(greeting).asUser()


class DemoServer(Server):
    """Publish the greeting tool, resource and prompt."""

    name = "Demo"
    tools = (GreetTool,)
    resources = (GreetingResource,)
    prompts = (GreetingPrompt,)
```

`greetings` se resuelve al construir el componente; `names`, al invocar el método. Estas clases concretas no necesitan un binding adicional. El cliente solo envía `{"name": "Ada"}`: `names` no pertenece al payload ni al JSON Schema. Una clave del payload no puede reemplazar un servicio inyectado con el mismo nombre. El handler puede recibir como máximo un payload tipado y su anotación debe corresponder al contrato de entrada declarado.

El recurso y el prompt muestran la misma inyección por constructor y método. Sus variables URI y argumentos se reciben por nombre; no son schemas de entrada de herramienta. También puedes inyectar servicios y `McpRequest` en los hooks tipados. Para contratos abstractos y ciclos de vida compartidos, consulta el [contenedor de servicios](/es/application/container/bindings-and-invocation).

### Contexto de la llamada

`McpRequest` expone `id`, `method`, `server_id`, `transport`, `arguments`, `params`, `meta`, `uri`, `uri_variables`, `input_responses`, `request_state`, `identity`, `authentication` y `clientCapabilities`. `McpContext` es un alias de `McpRequest`. En HTTP, `native_request` contiene el `Request` de Orionis que originó la llamada. En STDIO vale `None`. Los mappings del contexto son snapshots inmutables, incluidos sus valores anidados. Las capacidades pertenecen a la petición actual. En el handler puedes consultar `request.clientCapabilities.get("extensions", {})` para conocer las extensiones anunciadas.

Un parámetro `Request` HTTP solo puede resolverse en el transporte HTTP; utiliza `McpRequest` para componentes reutilizables en STDIO. Los parámetros sin una fuente válida fallan al compilar. No se admiten `*args` ni `**kwargs` en los handlers. Los valores predeterminados de parámetros ordinarios se usan como tales; no representan argumentos de herramienta adicionales fuera del contrato declarado.

Las instancias se construyen también durante los listados para comprobar visibilidad. Evita efectos de negocio en el constructor y estado de llamadas anteriores en servicios singleton.

```python
from orionis.mcp import McpRequest


def client_extensions(request: McpRequest):
    return request.clientCapabilities.get("extensions", {})
```

## Visibilidad y autorización

Los hooks opcionales se llaman `shouldRegister()` y `authorize()`. El primero decide si el componente está disponible; el segundo si la identidad puede acceder. Ambos se evalúan al listar y al invocar directamente:

```python
from orionis.mcp import McpRequest, McpResponse, Tool
from orionis.schemas import Schema


class PrivateInput(Schema):
    """Declare the message supplied by the MCP client."""

    message: str


class PrivateTool(Tool[PrivateInput]):
    """Restrict the message tool to authenticated callers."""

    name = "private-message"

    def shouldRegister(self, request: McpRequest) -> bool:
        """
        Expose this tool only to authenticated callers.

        Parameters
        ----------
        request : McpRequest
            Current MCP call and its trusted execution context.

        Returns
        -------
        bool
            Whether an authenticated identity is available.
        """
        return request.identity is not None

    async def authorize(self, request: McpRequest) -> bool:
        """
        Require an authenticated identity for access.

        Parameters
        ----------
        request : McpRequest
            Current MCP call and its trusted execution context.

        Returns
        -------
        bool
            Whether the current caller may access the primitive.
        """
        return request.identity is not None

    async def handle(self, payload: PrivateInput) -> McpResponse:
        """
        Return the message after access checks pass.

        Parameters
        ----------
        payload : PrivateInput
            Validated arguments supplied by the MCP client.

        Returns
        -------
        McpResponse
            Text response containing the validated message.
        """
        return McpResponse.text(payload.message)
```

Añade `PrivateTool` al servidor y configura la autenticación real del transporte para obtener una identidad. El ejemplo exige identidad, pero una operación sobre cuentas o documentos debe comprobar también el permiso específico mediante los servicios de la aplicación.

Si `shouldRegister()` devuelve falso, el componente desaparece del listado y la invocación responde como desconocido o no disponible. Si `authorize()` devuelve falso, también se omite del listado, pero una invocación directa se rechaza por autorización. Ocultar una herramienta no deja una vía de acceso directo sin comprobar.

### Exigir permisos de la aplicación

El ejemplo anterior que solo comprueba identidad no exige un permiso de aplicación. Para una operación privada, utiliza el [servicio compartido de acceso y la herramienta completos](/es/mcp/http-and-clients#mcp-component-authorization): devuelve desde `authorize()` la decisión del permiso efectivo. El servicio consulta el snapshot de `McpRequest.authentication` del framework e intersecta permisos de la identidad con abilities PAT/JWT; la metadata del cliente nunca es autoridad.

Los hooks se ejecutan antes de validar argumentos y también durante los listados. Recibe contexto/servicios, no un payload tipado. No devuelvas `await Auth.authorize(...)`: retorna `None` al permitir y lanza excepciones; utiliza una consulta booleana. Una policy dependiente del ID pertenece al flujo posterior a la entrada validada, antes de acceder al registro, y puede lanzar explícitamente `McpAuthorizationException` al denegar. El recorrido completo explica sus errores y el comportamiento de los streams.

Usa la comprobación booleana en el hook MCP. La segunda función muestra la comprobación por excepción en una acción HTTP autenticada independiente.

```python
from orionis.mcp import McpRequest
from orionis.support.facades import Auth

async def authorize(self, request: McpRequest) -> bool:
    return request.identity is not None and await Auth.can("reports.read")

async def report_status():
    await Auth.authorize("reports.read")
    return {"available": True}
```

## Metadata y anotaciones

| Campo | Uso |
| --- | --- |
| `name` | Identificador público estable. Si falta, se elimina `Tool` del nombre de clase y se convierte a kebab-case. |
| `title`, `description` | Nombre visible y explicación de la operación para el cliente. |
| `icons`, `meta`, `cache` | Iconos, metadata adicional y frescura declarada; `cache` no memoriza resultados en el servidor. |
| `annotations` | `ToolAnnotations` con `title`, `read_only`, `destructive`, `idempotent` y `open_world`. |

Los nombres explícitos admiten `[A-Za-z0-9_.-]{1,128}`. Los nombres duplicados en el catálogo de herramientas fallan al compilar. Las anotaciones son indicaciones al cliente: `read_only=True` no impide escrituras y `idempotent=True` no implementa deduplicación. Aplica esas garantías en tus servicios. Para agrupar un conjunto grande detrás de herramientas de búsqueda y ejecución, consulta `ToolCatalog` en [flujos avanzados](/es/mcp/advanced-workflows).

## Errores y validación

- Argumentos que no cumplen el contrato devuelven un resultado de herramienta con `isError: true` y el mensaje seguro `Invalid tool arguments`; no se ejecuta `handle()`.
- Para un fallo de negocio previsto, devuelve `McpResponse.error("mensaje seguro")`. No se exige el schema de salida de éxito en un resultado de error.
- Un fallo inesperado del handler o de su salida se reporta y produce `isError: true` con `Tool execution failed`, sin exponer el traceback al cliente.
- Un nombre desconocido, un problema de autorización o un sobre JSON-RPC inválido pertenece a la capa del protocolo; no es el mismo caso que un resultado de herramienta con `isError`.

La [guía HTTP](/es/mcp/http-and-clients) muestra cómo distinguir `error` de `result.isError` en el cliente.

## Comprobar el contrato sin red

Guarda este caso nativo como `tests/mcp/test_greeting_tool.py`, utilizando `DemoServer` de cualquiera de los dos ejemplos completos. Usa el contenedor y los bindings de la aplicación existente:

```python
"""Test the declared greeting tool with the current application's bindings."""

from app.mcp.servers.demo_server import DemoServer
from orionis.test import TestCase


class TestGreetingTool(TestCase):
    """Exercise the greeting contract inside the native application runner."""

    async def testGreeting(self) -> None:
        """Invoke the declared tool through the application's MCP test client.

        Returns
        -------
        None
            Assert the structured and text forms of the successful response.
        """
        client = await self.mcp(DemoServer)
        result = await client.tool("greet", {"name": "Ada"})
        result.assertOk()
        self.assertEqual(result.message["result"]["structuredContent"], "Hello, Ada!")
        result.assertTextContains("Hello, Ada!")
```

```shell
uv run orionis tests --start-dir tests/mcp --file-pattern test_greeting_tool.py --no-panel
```

`self.mcp()` recorre decodificación, scopes, invocación y serialización JSON-RPC usando la aplicación ya iniciada por el runner nativo. No crees otro `Container` ni otra aplicación para esta comprobación. Consulta la [guía de pruebas MCP](/es/mcp/testing) para bindings propios de la aplicación. Este caso no verifica autenticación HTTP ni compatibilidad con clientes externos.
