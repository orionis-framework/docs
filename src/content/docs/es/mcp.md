---
title: "Introducción a MCP"
description: "Crea servidores MCP con herramientas, recursos y prompts tipados; publícalos por HTTP o STDIO y conecta clientes compatibles."
editUrl: true
lastUpdated: false
---

**MCP (Model Context Protocol)** permite que un cliente descubra capacidades de una aplicación y las utilice mediante mensajes JSON-RPC. Orionis implementa el servidor: expone tus servicios de negocio como herramientas, recursos y prompts, valida sus contratos y ejecuta sus componentes mediante el contenedor de dependencias.

Declaras las clases, las reúnes en un `Server` y registras sus transportes. Orionis se encarga del protocolo; no necesitas escribir un parser JSON-RPC, un controlador HTTP para cada herramienta ni un bucle STDIO.

:::tip[Inspecciona tu servidor desde el navegador]
Abre [Orionis MCP Inspector](https://inspector.orionis-framework.com/es/) para descubrir herramientas, recursos y prompts, validar schemas, inspeccionar peticiones JSON-RPC y exportar informes de diagnóstico. Se conecta directamente a servidores HTTP con MCP `2026-07-28` stateless. Permite explícitamente `https://inspector.orionis-framework.com` en la configuración MCP: el núcleo `McpConfig` utiliza una lista de orígenes vacía por defecto. Tu endpoint también debe permitir las peticiones del navegador mediante CORS HTTP. Consulta las [pruebas en el navegador](/es/mcp/testing#inspeccionar-un-servidor-http-desde-el-navegador) para configurar ambas comprobaciones, también en aplicaciones existentes.
:::

## Qué componente necesitas

| Componente | Responsabilidad | Ejemplo |
| --- | --- | --- |
| `Server` | Reúne las capacidades que publica un servidor. | Un servidor de operaciones y otro de soporte, cada uno con su endpoint. |
| `Tool` | Ejecuta una operación con entrada y salida declaradas. | Consultar un pedido o crear una incidencia. |
| `Resource` | Entrega contenido identificado por una URI fija o una plantilla. | Leer `orders://reports/daily` o `orders://items/{order_id}`. |
| `Prompt` | Construye mensajes reutilizables para el cliente. | Preparar instrucciones para resumir un pedido. |

Una herramienta puede modificar datos si implementas esa operación. Un recurso proporciona contenido y un prompt devuelve mensajes: Orionis no llama automáticamente a un modelo de IA para resolverlos. Las clases deben formar parte de un servidor registrado; existir en un directorio no las publica.

## Revisión del protocolo admitida

Orionis admite **exclusivamente MCP `2026-07-28`**: es el valor de `MCP_PROTOCOL_VERSION` y el único elemento de `SUPPORTED_VERSIONS` en `orionis/mcp/protocol/constants.py`. Consulta la [especificación del protocolo MCP](https://modelcontextprotocol.io/docs/2026-07-28/learn/versioning).

Las peticiones son autocontenidas: incluyen la revisión y las capacidades del cliente en `params._meta`. El cliente puede consultar `server/discover` para conocer el servidor; no hay un paso previo `initialize` ni una sesión MCP que conservar. Las revisiones anteriores, `initialize` y `ping` no están implementados como métodos del núcleo. Un cliente limitado al handshake de revisiones anteriores necesita soporte para este protocolo antes de conectarse.

La revisión del **protocolo** es distinta de `Server.version`, que identifica tu propio servidor. Cambiar `Server.version` no selecciona una revisión MCP. El contrato de cabeceras y peticiones está en [HTTP y clientes](/es/mcp/http-and-clients).

## Recorrido de inicio

1. [Crea un servidor y registra sus rutas](/es/mcp/servers-and-routes): incluye un saludo completo y varios servidores independientes.
2. Crea [herramientas](/es/mcp/tools), [recursos](/es/mcp/resources) y [prompts](/es/mcp/prompts) con sus generadores CLI y contratos.
3. Elige las [respuestas y bloques de contenido](/es/mcp/responses-and-content) apropiados.
4. [Consulta el servidor por HTTP y comprueba los requisitos del cliente](/es/mcp/http-and-clients), o utiliza [STDIO y su configuración](/es/mcp/stdio-and-configuration) para un proceso local.
5. Incorpora [progreso, continuación, suscripciones y extensiones](/es/mcp/advanced-workflows) cuando lo necesites.
6. [Prueba las capacidades dentro del proceso](/es/mcp/testing) antes de integrarlas en un agente.

Los ejemplos se añaden a una aplicación Orionis ya [instalada](/es/getting-started/installation). Slim MCP incluye el contexto AI y un servidor de ejemplo. En otras variantes, registra tus rutas AI como indica la guía de servidores. Ejecuta los comandos desde la raíz del proyecto mediante `uv run orionis ...`. MCP utiliza los schemas nativos y el contenedor de la aplicación; sus handlers no necesitan otro contenedor ni otro event loop.

## Flujo de ejecución

En el arranque se cargan los registros de `routes/ai.py` y se compilan las declaraciones, schemas y planes de invocación. El mismo servidor compilado se puede publicar por HTTP y STDIO.

```mermaid
flowchart TD
    accTitle: Ejecución de componentes MCP en Orionis
    accDescr: HTTP y STDIO comparten la compilación, el dispatcher, la inyección y la validación de resultados.
    A["Clases Server, Tool, Resource y Prompt"] --> B["Registro Mcp.web o Mcp.local"]
    B --> C["Compilación de contratos al arrancar"]
    C --> D{"Transporte"}
    D --> E["HTTP: kernel API, middleware y validación del envelope"]
    D --> F["STDIO: mensajes JSON por línea"]
    E --> G["Dispatcher y contexto de la petición"]
    F --> G
    G --> H["Construcción del componente e inyección del constructor"]
    H --> I["Disponibilidad y autorización"]
    I --> J["Validación de entrada e invocación del handler"]
    J --> K["Normalización y validación de la respuesta"]
    K --> L["Resultado JSON-RPC o stream de mensajes"]
```

El diagrama muestra la ejecución de una primitiva; las operaciones de descubrimiento y listado consultan el catálogo compilado. Los servicios se pueden inyectar en constructores y métodos de `Tool`, `Resource` y `Prompt`, separados del payload del cliente. Consulta los [ejemplos de inyección](/es/mcp/tools#servicios-en-el-constructor-y-en-el-método) y el [contenedor](/es/application/container/bindings-and-invocation).

## Autenticar al solicitante y autorizar operaciones

Para un endpoint MCP privado, selecciona el guard PAT o JWT actual de la aplicación y exige su middleware de autenticación. Después comprueba permisos efectivos en el hook booleano `authorize()` de cada primitiva. Un rol o un token válido no conceden todas las operaciones, y `server/discover` no evalúa el hook de acceso de cada herramienta.

Sigue [el recorrido completo de autenticación](/es/mcp/http-and-clients#mcp-authentication): servicio de aplicación, herramienta/recurso/prompt protegidos, variantes de ruta, matriz de permisos/roles/scopes, clientes Bearer y errores esperados. Las [pruebas nativas de invitado](/es/mcp/testing#mcp-private-server-tests) cubren el rechazo de los hooks; las credenciales HTTP necesitan una prueba del endpoint. STDIO requiere su propia política de proceso confiable.

Para una operación abierta a cualquier usuario autenticado, incorpora este método a la primitiva y pruébalo con una solicitud anónima. Comprueba aparte los permisos efectivos de las operaciones sensibles.

```python
from orionis.mcp import McpRequest


class SignedInAccess:
    def authorize(self, request: McpRequest) -> bool:
        return request.identity is not None


def check_anonymous_request(request: McpRequest) -> None:
    assert request.identity is None
    assert not SignedInAccess().authorize(request)
```

## Acceso y aislamiento

Cada petición tiene un contexto independiente. Los datos de `params._meta`, incluidas las capacidades del cliente, son declaraciones del cliente y no acreditan su identidad. Una ruta MCP API no exige por sí sola credenciales: añade middleware de autenticación si debe ser privada y usa los hooks de autorización para controlar las operaciones. Una anotación como `readOnlyHint` describe la herramienta; no concede ni restringe permisos.

Los endpoints HTTP MCP utilizan la política de errores del protocolo: devuelven fallos JSON-RPC en lugar de páginas HTML de excepción. Ambos transportes comparten contratos y ejecución, pero solo HTTP dispone de una petición HTTP nativa. Las guías de componentes explican qué contexto está disponible.

El servidor utiliza límites configurables para payloads, concurrencia y suscripciones. El bus de notificaciones predeterminado pertenece al proceso actual y entrega eventos en vivo. La revisión stateless del protocolo no implica que la aplicación persista notificaciones ni comparta automáticamente su estado entre workers. Consulta [flujos avanzados](/es/mcp/advanced-workflows) y [configuración](/es/mcp/stdio-and-configuration) antes de desplegar varios procesos.
