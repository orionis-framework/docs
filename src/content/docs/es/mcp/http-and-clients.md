---
title: "Consultas HTTP y clientes MCP"
description: "Descubre servidores e invoca herramientas, recursos y prompts mediante HTTP, con cabeceras reflejadas y clientes compatibles con MCP 2026-07-28."
editUrl: true
lastUpdated: false
---

Utiliza el endpoint MCP que tu aplicación ya publica. Los ejemplos conservan `DemoServer` y `/mcp/demo` de [Servidores y rutas](/es/mcp/servers-and-routes) como nombres de sus componentes; adáptalos al servidor actual al integrarlos. El proceso HTTP sigue siendo el existente. Curl y los clientes Node independientes son comprobaciones opcionales del protocolo, no requisitos para invocar herramientas desde tu cliente MCP habitual.

## Un endpoint, varios métodos MCP

Todas las operaciones se envían mediante **POST al mismo endpoint**. Para listar herramientas no creas `/mcp/demo/tools` ni utilizas GET: envías `method: "tools/list"` en el cuerpo JSON-RPC.

<a id="mcp-dispatch"></a>

Para integraciones de aplicación, `await Mcp.dispatchHttp(request)` recibe una `Request` de Orionis que ya corresponde a un endpoint MCP y devuelve una `Response`. Localiza el transporte mediante la ruta normalizada y delega en él las comprobaciones del protocolo. La ruta creada por `Mcp.web()` ya realiza este despacho a través del gestor. Mantén la lógica de aplicación en el handler de la herramienta, recurso o prompt. Una integración personalizada debe conservar los middleware de la ruta y el contexto de confianza de la petición.

| Operación | Método MCP | Parámetros además de `_meta` |
| --- | --- | --- |
| Descubrir el servidor | `server/discover` | Ninguno. |
| Listar herramientas | `tools/list` | `cursor` opcional. |
| Ejecutar una herramienta | `tools/call` | `name` y `arguments`. |
| Listar recursos fijos | `resources/list` | `cursor` opcional. |
| Listar plantillas URI | `resources/templates/list` | `cursor` opcional. |
| Leer un recurso | `resources/read` | `uri`. |
| Listar prompts | `prompts/list` | `cursor` opcional. |
| Obtener un prompt | `prompts/get` | `name` y `arguments`, con valores string. |
| Autocompletar un argumento | `completion/complete` | `ref`, `argument` y `context` opcional; consulta [recursos](/es/mcp/resources) y [prompts](/es/mcp/prompts). |
| Escuchar cambios | `subscriptions/listen` | `notifications`; consulta [suscripciones](/es/mcp/advanced-workflows). |

`server/discover` permite inspeccionar las capacidades, pero no inicializa una sesión ni es un requisito previo para cada operación. Orionis implementa únicamente [MCP `2026-07-28`](/es/mcp#revisión-del-protocolo-admitida).

El adaptador llama a este método después de las comprobaciones de rutas y middleware.

```python
from orionis.support.facades import Mcp
from orionis.http import Request


async def dispatch_matched_request(request: Request):
    return await Mcp.dispatchHttp(request)
```

## Cabeceras y metadatos obligatorios

| Elemento | Valor y finalidad |
| --- | --- |
| `Content-Type` | Una única cabecera `application/json`; se admite su parámetro de charset. |
| `Accept` | Debe incluir explícitamente `application/json, text/event-stream` con calidad positiva para ambos. `*/*` no los sustituye. |
| `MCP-Protocol-Version` | `2026-07-28`, idéntico al valor de versión en `params._meta`. |
| `MCP-Method` | El mismo string que `method` en el envelope. |
| `MCP-Name` | En `tools/call` y `prompts/get`, el `name`; en `resources/read`, la `uri` completa. No se necesita para los listados. |
| `params._meta` | Incluye `io.modelcontextprotocol/protocolVersion` y `io.modelcontextprotocol/clientCapabilities` en cada petición. |

Estos requisitos de versión, método y nombre corresponden a solicitudes con `id`. Las notificaciones sin identificador no requieren cabeceras reflejadas ni se despachan como llamadas a herramientas; sí pasan por los controles HTTP y la validación del envelope antes del `202` vacío.

Las herramientas cuyo schema declare `x-mcp-header` requieren reflejar los argumentos presentes y no nulos en `MCP-Param-<nombre>`. Una cabecera para un argumento ausente o nulo también se rechaza. El transporte comprueba los valores antes de ejecutar el handler. No envíes una cabecera de sesión MCP: cada petición se procesa de forma independiente.

`MCP-Name` y los parámetros string reflejados admiten texto ASCII válido o el formato `=?base64?<Base64 de los bytes UTF-8>?=` para valores Unicode o que no pueden representarse literalmente en una cabecera. Los booleanos se reflejan como `true` o `false`; los enteros deben estar dentro del intervalo seguro de JSON, de `-9007199254740991` a `9007199254740991`. Utiliza una única ocurrencia de cada cabecera requerida. Los ejemplos siguientes usan nombres y URI ASCII.

<a id="mirrored-region"></a>

### Reflejar un argumento en una cabecera HTTP

Para una herramienta registrada como `weather`, usa este esquema de entrada.

```python
from orionis.schemas import Schema
from orionis.schemas.fields import Field
from orionis.schemas.metadata import ExtraJsonSchema


class WeatherInput(Schema):
    """
    Require a region mirrored in the HTTP request.
    """

    region: Field[str, ExtraJsonSchema({"x-mcp-header": "Region"})]
```

Si `params.arguments` es `{"region": "us-west1"}`, envía `MCP-Param-Region: us-west1` junto con `MCP-Name: weather` y las cabeceras habituales de `tools/call`. En una petición válida, la coincidencia permite el despacho. Si falta la cabecera o su valor es distinto, el transporte devuelve HTTP `400` con el error JSON-RPC `-32020` antes de ejecutar el handler. Esta vinculación pertenece a MCP. [Mantenla separada de la entrada de OpenAPI](/es/validation/declaring-schemas#schema-consumers).

### Orígenes del navegador

MCP comprueba que una cabecera `Origin` presente coincida exactamente con una entrada de `allowed_origins` y devuelve HTTP `403` si no coincide. Los orígenes deben contener solo esquema HTTP(S), host y puerto opcional, sin ruta ni barra final. No se admiten comodines ni excepciones implícitas para el mismo origen. Una lista vacía rechaza todo `Origin` presente; una petición sin esa cabecera supera la comprobación de origen.

El núcleo `McpConfig` lee `CORS_ALLOW_ORIGINS` con `[]` como valor de respaldo. Configura explícitamente los orígenes de confianza, por ejemplo `["https://inspector.orionis-framework.com"]` para usar el inspector. Un valor de entorno definido sustituye el respaldo configurado, incluido un `[]` explícito. Los clientes de navegador también necesitan las cabeceras de respuesta CORS HTTP adecuadas y un preflight `OPTIONS` correcto: superar la comprobación de origen MCP no configura esos requisitos. Consulta las [pruebas en el navegador](/es/mcp/testing#inspeccionar-un-servidor-http-desde-el-navegador) y la [configuración MCP](/es/mcp/stdio-and-configuration).

### Primera consulta con curl

Guarda este cuerpo UTF-8 en `discover.json`:

```json
{
  "jsonrpc": "2.0",
  "id": "discover-1",
  "method": "server/discover",
  "params": {
    "_meta": {
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientCapabilities": {}
    }
  }
}
```

Como comprobación opcional, envía esta petición al endpoint que ya publica la aplicación. Sustituye la URL ilustrativa `http://localhost:8000/mcp/demo` por ese endpoint real. En Windows puedes utilizar `curl.exe`; en otros sistemas, `curl`.

```shell
curl.exe --request POST http://localhost:8000/mcp/demo --header "Content-Type: application/json" --header "Accept: application/json, text/event-stream" --header "MCP-Protocol-Version: 2026-07-28" --header "MCP-Method: server/discover" --data-binary "@discover.json"
```

El resultado conserva `id: "discover-1"` y contiene `result.supportedVersions`, `result.capabilities` y la identidad del servidor en `result._meta["io.modelcontextprotocol/serverInfo"]`. Las respuestas completadas incluyen `resultType: "complete"`; las operaciones cacheables incluyen también `ttlMs` y `cacheScope`.

Envía un `id` string o entero en las solicitudes de las que esperas resultado. Una notificación sin `id` recibe HTTP `202` sin cuerpo; no se usa como sustituto de una llamada `tools/call` que deba ejecutarse y responder.

## Consultas completas con JavaScript

Si necesitas una comprobación independiente opcional de operaciones finitas, coloca este helper de cliente en un script de la aplicación. Recibe el endpoint existente desde `MCP_URL` en ese proceso cliente o su primer argumento; no edita configuración de la aplicación ni inicia un servidor. Añade los bloques de consulta elegidos e invoca `node mcp-http.mjs` con ese endpoint cuando no exista un valor de entorno del cliente.

```javascript
const endpoint = process.env.MCP_URL || process.argv[2];
if (!endpoint) {
    throw new TypeError("Pass the existing application MCP endpoint as an argument or MCP_URL.");
}
const accessToken = process.env.MCP_ACCESS_TOKEN;
let nextId = 1;

async function rpc(method, params = {}) {
    const id = nextId++;
    const headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2026-07-28",
        "MCP-Method": method,
    };
    if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
    if (["tools/call", "prompts/get", "resources/read"].includes(method)) {
        headers["MCP-Name"] = method === "resources/read" ? params.uri : params.name;
    }

    const response = await fetch(endpoint, {
        method: "POST",
        redirect: "error",
        headers,
        signal: AbortSignal.timeout(15000),
        body: JSON.stringify({
            jsonrpc: "2.0",
            id,
            method,
            params: {
                ...params,
                _meta: {
                    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                    "io.modelcontextprotocol/clientCapabilities": {},
                },
            },
        }),
    });

    if (!response.headers.get("content-type")?.startsWith("application/json")) {
        await response.body?.cancel();
        throw new Error("Expected a finite JSON response");
    }
    const envelope = await response.json();
    if (!response.ok || envelope.error) {
        throw new Error(JSON.stringify({ status: response.status, error: envelope.error }));
    }
    if (envelope.id !== id) {
        throw new Error("Unexpected response ID");
    }
    return envelope.result;
}
```

La función refleja las cabeceras del método y del nombre/URI, añade metadata y comprueba HTTP, JSON-RPC e identidad de respuesta. Usa los identificadores ASCII del ejemplo y procesa respuestas JSON finitas. Para herramientas con cabeceras propias o flujos SSE, adapta el transporte según su contrato.

### Descubrir capacidades e identidad

```javascript
const server = await rpc("server/discover");
console.log(server.supportedVersions); // ["2026-07-28"]
console.log(server.capabilities);
console.log(server._meta["io.modelcontextprotocol/serverInfo"]);
```

La metadata describe las capacidades del cliente en cada llamada. El objeto vacío declara que no ofrece capacidades adicionales; no habilita elicitation ni suscripciones por sí solo.

### Listar e invocar herramientas

```javascript
const tools = await rpc("tools/list");
console.log(tools.tools);

const greeting = await rpc("tools/call", {
    name: "greet",
    arguments: { name: "Ada" },
});
console.log(greeting.structuredContent); // Hello, Ada!
console.log(greeting.isError === true);
```

`tools/list` devuelve descripciones y schemas; no ejecuta herramientas. `tools/call` ejecuta `greet` con su payload validado. Un resultado de negocio con `isError: true` es distinto de `envelope.error`: revisa ambos según la operación. Consulta [Herramientas](/es/mcp/tools).

### Listar y leer recursos

```javascript
const resources = await rpc("resources/list");
console.log(resources.resources);

const templates = await rpc("resources/templates/list");
console.log(templates.resourceTemplates);

const content = await rpc("resources/read", {
    uri: "demo://greetings/Ada",
});
console.log(content.contents);
```

En el ejemplo básico, `GreetingResource` declara una plantilla: aparece en `resourceTemplates` y la lista de recursos fijos puede estar vacía. `resources/read` recibe la URI concreta, no `demo://greetings/{name}`. Un recurso no es una URL HTTP que debas abrir en el navegador ni concede acceso al filesystem. Consulta [Recursos](/es/mcp/resources).

### Listar y obtener prompts

```javascript
const prompts = await rpc("prompts/list");
console.log(prompts.prompts);

const prompt = await rpc("prompts/get", {
    name: "greeting",
    arguments: { name: "Ada" },
});
console.log(prompt.messages);
```

`prompts/list` describe nombres y argumentos; `prompts/get` devuelve mensajes con sus roles y bloques de contenido. Obtener un prompt no ejecuta un modelo. Sus argumentos tienen valores string aunque su texto represente un número. Consulta [Prompts](/es/mcp/prompts).

### Recorrer todas las páginas

Añade este helper si el catálogo contiene más entradas de las que caben en una página:

```javascript
async function listAll(method, field) {
    const entries = [];
    let cursor;
    do {
        const page = await rpc(method, cursor === undefined ? {} : { cursor });
        entries.push(...page[field]);
        cursor = page.nextCursor;
    } while (cursor !== undefined);
    return entries;
}

console.log(await listAll("tools/list", "tools"));
```

`nextCursor` es opaco: devuélvelo sin modificar al mismo servidor y método, conservando las credenciales. El tamaño de página procede de `default_page_size`; las peticiones no ofrecen `limit` ni `page_size`. Si el catálogo o el acceso cambian y un cursor deja de ser válido, reinicia el listado.

## JSON, SSE y ciclo de vida HTTP

Una operación finita devuelve JSON. El progreso de una herramienta o una suscripción puede mantener la **misma respuesta POST** abierta y emitir mensajes JSON-RPC por SSE. Selecciona el lector a partir del `Content-Type` real; el helper anterior está destinado a resultados finitos.

`GET` no abre un canal SSE MCP independiente y `EventSource` no sirve para realizar estas llamadas POST. No hay sesión identificada mediante `Mcp-Session-Id` ni un endpoint DELETE para cerrarla. `OPTIONS` lo atiende el kernel como introspección HTTP, no como método MCP. Consulta [Flujos avanzados](/es/mcp/advanced-workflows) para progreso y cancelación.

```mermaid
sequenceDiagram
    accTitle: Ciclo de una operación MCP por HTTP
    accDescr: Una petición POST atraviesa los controles HTTP y el dispatcher y recibe JSON o SSE en la misma respuesta.
    participant C as Cliente
    participant H as HTTP Orionis
    participant M as Dispatcher MCP
    participant P as Componente
    C->>H: POST + cabeceras + JSON-RPC con _meta
    H->>H: Origen, middleware API y validación HTTP
    H->>M: Método, parámetros y contexto
    M->>P: Construir, autorizar e invocar
    P-->>M: McpResponse o flujo
    M-->>H: Envelope validado
    H-->>C: JSON finito o SSE en la misma respuesta
```

## Configurar Hermes Agent y otros clientes

Los endpoints `/mcp/demo` y `/mcp/support` se registran en el ejemplo de [varios servidores](/es/mcp/servers-and-routes). Configura en el cliente la URL completa del servidor, sus credenciales y una implementación del protocolo **MCP `2026-07-28`**.

Comprueba estos requisitos en la versión concreta de Hermes Agent o del cliente que utilices:

- Descubrimiento mediante `server/discover`, sin exigir `initialize` ni una sesión MCP anterior.
- Metadata de versión y capacidades en cada solicitud y las cabeceras HTTP reflejadas que describe esta guía.
- Consumo de JSON finito y de mensajes SSE en la respuesta POST cuando la operación lo requiera.
- Soporte explícito de las capacidades avanzadas que anuncie el cliente, como continuación o suscripciones.

La configuración de un cliente pertenece a ese producto. Las claves `mcpServers`, `mcp_servers` o una opción llamada `stateless` no constituyen un contrato de configuración de Orionis ni demuestran compatibilidad con esta revisión. Verifica el formato y el soporte en la documentación de la versión instalada. Puedes comprobar primero el endpoint mediante el helper JavaScript anterior o [Orionis MCP Inspector](/es/mcp/testing#inspeccionar-un-servidor-http-desde-el-navegador).

Si permites llamadas paralelas desde el cliente, diseña tus herramientas para esa concurrencia y conserva los límites de admisión del servidor. Ejecutar en paralelo no convierte una operación en idempotente.

<a id="endpoints-privados"></a>
<a id="mcp-authentication"></a>

## Autenticación en la aplicación existente

Protege **dos límites**: la autenticación establece quién llamó al endpoint HTTP; la autorización decide qué operaciones MCP pueden realizar esa identidad y su credencial. Registrar `Mcp.web()` no convierte el endpoint en privado. Resolver una identidad Bearer permite un invitado cuando falta la credencial; para exigir autenticación debes añadir middleware.

Conserva la aplicación, proveedor de identidad, cuentas, permisos, claves, base de datos y proceso HTTP actuales. Los módulos siguientes añaden controles de acceso a informes; no crean cuentas, emiten credenciales, preparan tablas ni rehacen el login. Si ya tienes un servicio o servidor equivalente, integra allí las comprobaciones y conserva sus demás componentes.

| Credencial/transporte | Cómo utilizarlo |
| --- | --- |
| Token personal existente (PAT) | Selecciona `token` y exige `AuthenticateTokenMiddleware`. Envía el valor original `NewAccessToken.plain_text` como Bearer, no el hash SQL ni el ID del token. |
| Access token JWT existente | Selecciona `jwt` y exige `AuthenticateJwtMiddleware`; el perfil JWT debe estar habilitado y configurado. Envía el **access token**, nunca el refresh token. |
| Cookie de sesión del navegador | La ruta MCP tiene semántica API. El login WEB no autentica este endpoint Bearer. Utiliza el flujo autorizado de emisión PAT/JWT de la aplicación. |
| STDIO o cliente de pruebas en proceso | No ejecutan middleware HTTP ni intercambian cabeceras Bearer. La llamada nativa empieza como invitada salvo que una integración confiable de la aplicación establezca su contexto. Consulta [acceso STDIO](/es/mcp/stdio-and-configuration#contexto-y-acceso). |

### 1. Definir los permisos desde un servicio de aplicación

Guarda este módulo completo con un nombre disponible. Consulta el contexto establecido por el framework, nunca `params._meta`, las capacidades del cliente ni un rol declarado en los argumentos:

```python title="app/services/mcp_report_access.py"
"""Evaluate report access using the current MCP authentication context."""

from orionis.mcp import McpRequest


class McpReportAccess:
    """Apply application permissions and credential limits to MCP operations."""

    async def canRead(self, request: McpRequest) -> bool:
        """Allow a report reader whose credential permits the operation.

        Parameters
        ----------
        request : McpRequest
            MCP request carrying the framework's trusted authentication context.

        Returns
        -------
        bool
            Whether the current identity and credential allow reports.read.
        """
        context = request.authentication
        if context.isGuest:
            return False
        snapshot = await context.authorization()
        return context.isAuthenticated and snapshot.can("reports.read")

    async def canReview(self, request: McpRequest) -> bool:
        """Require reviewer membership and the effective report permission.

        Parameters
        ----------
        request : McpRequest
            MCP request carrying the framework's trusted authentication context.

        Returns
        -------
        bool
            Whether role membership and the credential permit report reading.
        """
        context = request.authentication
        if context.isGuest:
            return False
        snapshot = await context.authorization()
        return (
            context.isAuthenticated
            and snapshot.hasRole("report-reviewer")
            and snapshot.can("reports.read")
        )
```

`authorization()` obtiene un snapshot local a la petición. `can("reports.read")` exige tanto el permiso de la identidad, directo o heredado de un rol, como la posibilidad de utilizarlo dentro de las abilities/scopes de esa credencial. Después de la consulta asíncrona, el servicio confirma además que el contexto continúe autenticado.

`hasRole("report-reviewer")` solo consulta membresía. Combinarlo con `can()` impide que el rol evada las restricciones de un PAT/JWT. Estos nombres son política de la aplicación: no crean roles ni conceden permisos. Reutiliza las asignaciones actuales y el perfil de emisión seleccionado por el servidor; consulta [roles y permisos](/es/authentication/authorization) y [permisos y scopes JWT](/es/authentication/jwt-authorization).

| Permiso de la identidad | Abilities/scopes de la credencial | Rol reviewer | Herramienta/recurso de lectura | Prompt de revisión |
| --- | --- | --- | --- | --- |
| `reports.read` | Contiene `reports.read` | No | Permitido | Denegado |
| `reports.read` | Contiene `reports.read` | Sí | Permitido | Permitido |
| `reports.read` | Vacío o solo otra capacidad | Sí | Denegado | Denegado |
| Sin `reports.read` | Contiene `reports.read` | Sí | Denegado | Denegado |
| `reports.read` | PAT sin restricción (`None`) | Sí | Permitido | Permitido |

Esta fila `None` describe un PAT sin restricciones. JWT siempre aporta un conjunto explícito de scopes, que puede estar vacío. Una credencial sin restricción sigue necesitando el permiso de la identidad. Un conjunto vacío de abilities no permite ninguna. Un claim JWT llamado `roles` o una herramienta llamada `report-preview` no conceden automáticamente `reports.read`.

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

<a id="mcp-component-authorization"></a>

### 2. Aplicar la política a herramientas, recursos y prompts

Guarda este módulo completo o añade sus tres componentes al servidor actual. La herramienta devuelve una etiqueta de **preview** y el identificador real del solicitante; no simula consultar ni modificar registros de negocio. El recurso y el prompt contienen texto fijo de ejemplo. Los tres utilizan la misma política de aplicación:

```python title="app/mcp/servers/private_reports_server.py"
"""Expose report previews with per-component MCP authorization."""

from app.services.mcp_report_access import McpReportAccess
from orionis.mcp import McpRequest, McpResponse, Prompt, Resource, Server, Tool
from orionis.schemas import Schema
from orionis.schemas.constraints import MaxLength, MinLength
from orionis.schemas.fields import Field


class ReportPreviewInput(Schema, forbid_unknown_fields=True):
    """Accept a bounded label for the authorized preview."""

    label: Field[str, MinLength(1), MaxLength(80)]


class ReportPreviewTool(Tool[ReportPreviewInput]):
    """Return a preview label and the authenticated caller's identifier."""

    name = "report-preview"
    description = "Preview report metadata without reading business records."

    async def authorize(self, request: McpRequest, access: McpReportAccess) -> bool:
        """Require the effective reports.read permission before validation.

        Parameters
        ----------
        request : McpRequest
            Current MCP call with server-established authentication.
        access : McpReportAccess
            Application policy supplied by the container.

        Returns
        -------
        bool
            Whether the operation may continue.
        """
        return await access.canRead(request)

    async def handle(
        self, payload: ReportPreviewInput, request: McpRequest,
    ) -> McpResponse:
        """Return metadata after authorization and argument validation.

        Parameters
        ----------
        payload : ReportPreviewInput
            Validated preview arguments.
        request : McpRequest
            Current MCP request carrying the resolved identity.

        Returns
        -------
        McpResponse
            Structured preview metadata without credentials or business writes.
        """
        identity = request.identity
        return McpResponse.structured({
            "label": payload.label,
            "requested_by": str(identity.getAuthIdentifier()) if identity else None,
            "guard": request.authentication.guard,
        })


class PrivateReportGuide(Resource):
    """Expose fixed guidance only to authorized report readers."""

    name = "private-report-guide"
    uri = "reports://access-guide"
    mime_type = "text/plain"

    async def authorize(self, request: McpRequest, access: McpReportAccess) -> bool:
        """Apply the same report permission to resource access.

        Parameters
        ----------
        request : McpRequest
            Current MCP call with server-established authentication.
        access : McpReportAccess
            Shared application access policy.

        Returns
        -------
        bool
            Whether listing or reading this resource is allowed.
        """
        return await access.canRead(request)

    async def handle(self) -> McpResponse:
        """Return guidance after the resource access check succeeds.

        Returns
        -------
        McpResponse
            Private guidance without loading application records.
        """
        return McpResponse.text(
            "Read reports through the application's authorized service.",
        )


class ReviewReportPrompt(Prompt):
    """Restrict report review instructions to authorized reviewers."""

    name = "review-report"
    description = "Prepare review instructions for an authorized reviewer."

    async def authorize(self, request: McpRequest, access: McpReportAccess) -> bool:
        """Require reviewer membership and the effective report permission.

        Parameters
        ----------
        request : McpRequest
            Current MCP call with server-established authentication.
        access : McpReportAccess
            Shared application access policy.

        Returns
        -------
        bool
            Whether listing or obtaining the prompt is allowed.
        """
        return await access.canReview(request)

    async def handle(self) -> McpResponse:
        """Build review instructions after the access check succeeds.

        Returns
        -------
        McpResponse
            User message for the client to review before use.
        """
        return McpResponse.text("Review only reports the current identity may access.")


class PrivateReportsServer(Server):
    """Publish independently protected report tools, resources and prompts."""

    name = "PrivateReports"
    version = "1.0.0"
    tools = (ReportPreviewTool,)
    resources = (PrivateReportGuide,)
    prompts = (ReviewReportPrompt,)
```

`authorize()` devuelve un booleano: `False` omite el componente en los listados y deniega el acceso directo. Utiliza el mismo hook en cada primitiva que necesite protección. No existe una puerta automática `Server.authorize()` que cubra todo el catálogo.

Los hooks de disponibilidad y autorización se ejecutan antes de validar los argumentos de una herramienta. No inyectes `ReportPreviewInput` en esos hooks ni trates `request.arguments` como datos validados. Evita escrituras de negocio en constructores y hooks: listar el catálogo puede construir el componente y ejecutarlos.

Para una policy de un registro concreto, carga ese registro mediante el servicio de la aplicación **después de validar la entrada** y evalúa una consulta booleana como `await Auth.allows("view", record)`. Si deniega, lanza explícitamente `McpAuthorizationException` desde `orionis.mcp.exceptions`. Una credencial restringida necesita la ability literal `view` para esa policy; si además comprueba `reports.read`, necesita ambas. Consulta [policies de recursos](/es/authentication/policies).

No uses `return await Auth.authorize(...)` como hook MCP: esa API devuelve `None` al permitir y lanza excepciones de autenticación/autorización al denegar. Una excepción Auth ordinaria dentro de una herramienta puede convertirse en `result.isError=true` en lugar del error MCP de acceso denegado; una excepción ordinaria del hook puede convertirse en error interno. Usa consultas booleanas en los hooks.

```python
from orionis.support.facades import Auth
from orionis.mcp.exceptions import McpAuthorizationException


async def require_view(record):
    if not await Auth.allows("view", record):
        raise McpAuthorizationException()
    return record
```

### 3. Exigir autenticación en el endpoint HTTP actual

En el archivo AI que el bootstrap **ya carga**, normalmente `routes/ai.py`, utiliza esta variante PAT. Actualiza un registro equivalente existente en lugar de duplicar la ruta; conserva las demás rutas, middleware y prefijos de despliegue:

```python title="routes/ai.py"
"""Protect the MCP endpoint in the existing AI route file."""

from app.mcp.servers.private_reports_server import PrivateReportsServer
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.support.facades import Mcp

Mcp.web("/mcp/reports", PrivateReportsServer).authGuard("token").middleware(
    AuthenticateTokenMiddleware,
)
```

El `.authGuard("token")` explícito conserva PAT para esta ruta aunque el valor predeterminado de la aplicación sea JWT. No añadas `.public`: omite la resolución automática de identidad. Todas las operaciones MCP de este endpoint protegido, incluidos `server/discover` y los listados, requieren una credencial válida.

Si la aplicación ya utiliza [JWT](/es/authentication/jwt), selecciona esta **alternativa** en el mismo registro; utiliza solo una variante:

```python title="routes/ai.py"
"""Select the existing JWT profile for the MCP endpoint."""

from app.mcp.servers.private_reports_server import PrivateReportsServer
from orionis.auth.middleware import AuthenticateJwtMiddleware
from orionis.support.facades import Mcp

Mcp.web("/mcp/reports", PrivateReportsServer).authGuard("jwt").middleware(
    AuthenticateJwtMiddleware,
)
```

Cambiar una ruta no requiere reemplazar el `AUTH_API_GUARD` global, las claves, la configuración ni el bootstrap de la aplicación. Un perfil JWT desactivado/incompleto o una combinación incompatible de guard y middleware es un problema de configuración; corrige la integración seleccionada en lugar de tratarlo como un token incorrecto del usuario. Conserva el servidor actual y su mecanismo normal de recarga.

No asumas que `Mcp.local()` hereda esta política HTTP. Un handle local privado necesita su propia política de proceso confiable y conserva los hooks de las primitivas.

Para una demostración local independiente, registra una vez el servidor público de saludos. Los informes privados permanecen en el endpoint HTTP protegido.

```python
from app.mcp.servers.demo_server import DemoServer
from orionis.support.facades import Mcp

Mcp.local("demo", DemoServer)
```

<a id="mcp-client-credentials"></a>

### 4. Enviar la credencial en cada petición

Utiliza una credencial ya emitida mediante el flujo autorizado de la aplicación: [emisión PAT](/es/authentication/personal-access-tokens) o [emisión y renovación JWT](/es/authentication/jwt). Un PAT no es un JWT; ambos formatos Bearer requieren su guard correspondiente. Renueva JWT mediante el flujo de refresh existente y envía el **access** resultante en las siguientes llamadas MCP. MCP no lo renueva automáticamente.

El helper Node opcional anterior consulta `MCP_ACCESS_TOKEN`. Para una comprobación curl opcional, guarda el siguiente cuerpo como `mcp-report-call.json`:

```json
{
  "jsonrpc": "2.0",
  "id": "auth-1",
  "method": "tools/call",
  "params": {
    "name": "report-preview",
    "arguments": {
      "label": "Daily report"
    },
    "_meta": {
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientCapabilities": {}
    }
  }
}
```

Define `MCP_URL` en el **proceso cliente** con el endpoint protegido real, incluido su origen y prefijo actuales. Obtén `MCP_ACCESS_TOKEN` mediante tu mecanismo habitual de credenciales y mantén su valor fuera de los archivos versionados. Son entradas del cliente, no cambios al `.env` de la aplicación.

Bash:

```bash
curl "$MCP_URL" \
  --header "Authorization: Bearer $MCP_ACCESS_TOKEN" \
  --header "Content-Type: application/json" \
  --header "Accept: application/json, text/event-stream" \
  --header "MCP-Protocol-Version: 2026-07-28" \
  --header "MCP-Method: tools/call" \
  --header "MCP-Name: report-preview" \
  --data-binary @mcp-report-call.json
```

PowerShell:

```powershell
curl.exe "$env:MCP_URL" `
  --header "Authorization: Bearer $env:MCP_ACCESS_TOKEN" `
  --header "Content-Type: application/json" `
  --header "Accept: application/json, text/event-stream" `
  --header "MCP-Protocol-Version: 2026-07-28" `
  --header "MCP-Method: tools/call" `
  --header "MCP-Name: report-preview" `
  --data-binary "@mcp-report-call.json"
```

No incluyas credenciales en la URL, `arguments`, `_meta` ni capacidades del cliente. Utiliza HTTPS para el endpoint publicado y evita registrar valores Bearer. Conserva todas las cabeceras MCP: `Authorization` por sí sola no forma una petición MCP válida. El helper Node rechaza redirecciones en lugar de reenviar una petición privada hacia otro endpoint.

En [Orionis MCP Inspector](/es/mcp/testing#inspeccionar-un-servidor-http-desde-el-navegador), elige **Autenticación → Token Bearer** y pega solo la credencial en **Credencial**; el inspector añade `Bearer `. Desconecta antes de cambiarla y vuelve a conectar después. Envía cabeceras Bearer, no la cookie del login WEB. Para el navegador, permite además su origen MCP exacto y la cabecera de petición `Authorization` mediante CORS HTTP; un preflight correcto no debe exigir la credencial del POST. El Bearer manual no requiere activar credenciales de cookies.

La [especificación de autorización HTTP de MCP](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) describe un flujo OAuth. Las rutas anteriores muestran validación PAT/JWT de Orionis y configuración Bearer explícita; no proporcionan discovery OAuth, consentimiento ni endpoints de tokens. Un cliente que exija negociación OAuth automática necesita una integración de autorización compatible; aceptar un token manual no demuestra esa compatibilidad.

<a id="mcp-authentication-results"></a>

### 5. Comprobar autenticación y autorización por separado

| Comprobación | Resultado esperado en este ejemplo |
| --- | --- |
| POST protegido sin credencial o con PAT inválido | HTTP `401`, error JSON-RPC y `WWW-Authenticate: Bearer`; no debe devolver un login HTML. |
| Access JWT expirado/inválido | HTTP `401`, con `WWW-Authenticate: Bearer error="invalid_token"`. |
| Más de una cabecera `Authorization` en la ruta JWT, incluso idénticas | HTTP `400`, con `WWW-Authenticate: Bearer error="invalid_request"`. |
| Identidad válida sin `reports.read` o sin el scope requerido en su token | El listado omite herramienta/recurso; la llamada directa denegada por `authorize()` devuelve HTTP `403`, JSON-RPC `-32602` (`Access denied`). |
| `reports.read` permitido, sin rol reviewer | Funcionan herramienta/recurso; el prompt de revisión sigue oculto y denegado. |
| Permiso, scope y rol reviewer coincidentes | Los tres componentes del ejemplo son accesibles. |
| `Origin` del navegador no permitido | HTTP `403` de la política de origen, independientemente de la validez del token. |

`server/discover` describe las capacidades e instrucciones estáticas del servidor; no ejecuta el hook de autorización de cada primitiva. Un discovery autorizado no demuestra que puedas invocar una herramienta. Lista e invoca directamente la operación real. `shouldRegister() == False` también oculta una entrada, pero la llamada directa informa desconocida/no disponible (`-32602`, HTTP `400`) en lugar de denegación de autorización.

Cada POST se autentica independientemente. Revocar un PAT afecta a las autenticaciones siguientes. Revocar el estado de refresh JWT no invalida inmediatamente un access JWT: siguen aplicando su expiración y leeway. Un stream abierto conserva su contexto y snapshot de autorización cacheado; no revalida el token por cada fragmento. Renueva/cierra las conexiones según la política de la aplicación. Los hooks de suscripción de recursos vuelven a ejecutarse para las actualizaciones, pero usar un snapshot cacheado de la petición no demuestra una nueva comprobación de revocación. Una vez iniciado SSE, HTTP permanece en `200`; ciertos fallos de herramientas pueden convertirse en frames de error del protocolo, mientras un fallo de suscripción, desconexión o transporte puede cerrar el stream sin frame de error final.

Las [pruebas nativas de invitado](/es/mcp/testing#mcp-private-server-tests) verifican hooks y aislamiento de metadata. No envían un Bearer ni validan el guard HTTP: comprueba también esta matriz contra el endpoint mediante tu cliente actual.

## Diagnosticar una consulta

| Síntoma | Comprobación |
| --- | --- |
| HTTP `405` | Utiliza POST al endpoint registrado; GET y DELETE no ejecutan operaciones MCP. |
| HTTP `406` | Incluye ambos tipos explícitos en `Accept` y no les asignes `q=0`. |
| HTTP `415` | Envía un único `Content-Type: application/json` y un cuerpo JSON. |
| HTTP `403` por origen | Un `Origin` presente debe coincidir exactamente con `allowed_origins`. Comprueba si `CORS_ALLOW_ORIGINS` reemplazó el valor predeterminado del inspector. Uno ausente supera la comprobación; `[]` rechaza todo origen presente. |
| Error `-32020` | Falta una cabecera reflejada, está repetida o difiere del cuerpo. Revisa versión, método y nombre/URI. |
| Error `-32022` | Revisión no soportada: consulta `error.data.supported`. |
| Error `-32601` | Método inexistente, como `initialize` o `ping`. |
| Error `-32602` | Parámetros, cursor o primitiva inválidos; la autorización denegada también puede usarlo con HTTP `403`. |
| HTTP `413` o `503` | Tamaño de petición o capacidad activa excedidos. Un stream abierto conserva su plaza hasta cerrarse. |
| `resources/list` vacío | Comprueba las plantillas en `resources/templates/list` y los hooks de visibilidad. |

Para límites y orígenes, consulta [STDIO y configuración](/es/mcp/stdio-and-configuration). Para errores de negocio y resultados, consulta [Respuestas MCP](/es/mcp/responses-and-content).
