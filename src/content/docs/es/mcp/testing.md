---
title: "Probar herramientas MCP dentro del proceso"
description: "Prueba servidores MCP con el dispatcher real, valida resultados y errores, cierra suscripciones y comprueba la integración HTTP desde el navegador."
editUrl: true
lastUpdated: false
---

Este capítulo ofrece comprobación opcional de los componentes MCP ya integrados en tu aplicación. Para probar su comportamiento real, importa la clase de servidor que publica. El módulo completo siguiente es un fixture de saludo aislado que puedes añadir en `tests/integration/test_greeting_mcp.py` si la ruta está libre; no reemplaza declaraciones de la aplicación ni requiere una ruta HTTP u otro servidor.

El cliente MCP envía JSON-RPC codificado al dispatcher real y abre un scope nuevo por llamada. Es una prueba de integración del protocolo y del contenedor, sin sockets. No sustituye una prueba de un proxy HTTP, origen autorizado o transporte stdio. La declaración del servidor siguiente pertenece al módulo de prueba y se ejecuta bajo el runner de Orionis.

## Ejemplos

### Ejercitar una herramienta MCP real

```python
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions and exception checks.
"""Verify greeting tools through the native MCP dispatcher."""

from orionis.mcp import McpResponse, Server, Tool
from orionis.schemas import Schema
from orionis.test import TestCase


class GreetingInput(Schema):
    """Declare the greeting input."""

    name: str


class HelloTool(Tool[GreetingInput]):
    """Return greeting content for a validated name."""

    name = "hello"

    def handle(self, payload: GreetingInput) -> McpResponse:
        """
        Build a greeting for the supplied name.

        Parameters
        ----------
        payload : GreetingInput
            Validated greeting input.

        Returns
        -------
        McpResponse
            Greeting text content.
        """
        return McpResponse.text(f"Hello, {payload.name}")


class GreetingServer(Server):
    """Publish the greeting tool and list-change capability."""

    name = "greetings"
    tools = (HelloTool,)
    list_changed = True


class TestGreetingServer(TestCase):
    """Verify the greeting server's serialized protocol results."""

    async def testHello(self) -> None:
        """
        Require a successful greeting result.

        Returns
        -------
        None
            Verify the result and its text content.
        """
        client = await self.mcp(GreetingServer)
        response = await client.tool("hello", {"name": "Ada"})
        response.assertOk()
        response.assertTextContains("Hello, Ada")
        self.assertEqual(response.notifications, ())

    async def testInvalidInput(self) -> None:
        """
        Reject an input missing the required name.

        Returns
        -------
        None
            Verify the tool error and success assertion.
        """
        client = await self.mcp(GreetingServer)
        response = await client.tool("hello", {})
        self.assertTrue(response.message["result"]["isError"])
        with self.assertRaises(AssertionError):
            response.assertOk()

    async def testUnsupportedVersion(self) -> None:
        """
        Reject an unsupported protocol revision.

        Returns
        -------
        None
            Verify the error and the supplied correlation ID.
        """
        client = await self.mcp(GreetingServer)
        response = await client.request(
            "server/discover",
            meta={"io.modelcontextprotocol/protocolVersion": "unsupported"},
            request_id="unsupported-version",
        )
        self.assertEqual(response.message["id"], "unsupported-version")
        self.assertEqual(response.message["error"]["code"], -32022)
```

## Ejecutar e interpretar la prueba

```shell
uv run orionis tests --start-dir tests/integration --file-pattern "test_greeting_mcp.py"
```

El módulo inicial contiene tres pruebas y debe terminar con código de salida 0. Si agregas la prueba de suscripción siguiente, se ejecutan cuatro. Si tu aplicación declara un comando propio llamado `tests`, utiliza `uv run orionis test` para seleccionar el runner integrado. `assertOk()` rechaza errores JSON-RPC y resultados de herramienta marcados `isError=True`; `assertTextContains()` comprueba el texto devuelto. El ejemplo devuelve `McpResponse.text(...)`. Para devolver varios contenidos o continuar tras solicitar datos al cliente, consulta [respuestas MCP](/es/mcp/responses-and-content) y [flujos avanzados](/es/mcp/advanced-workflows). Para probar una herramienta de tu aplicación, importa su servidor real en vez de declarar el servidor del ejemplo y llámala con entradas representativas.

### Cliente, configuración y aserciones

Importa `McpTestClient`, `McpTestResponse` y `TestCase` desde `orionis.test`. `await self.mcp(ServerClass, config=None, *, app=None)` utiliza la aplicación activa salvo que le pases otro contenedor mediante `app`. Puedes construirlo directamente con `McpTestClient(container, ServerClass, config=None)`, sin abrir un listener. También acepta un `CompiledMcpServer` y reutiliza sus contratos.

Omitir `config` crea `McpConfig()` con sus valores de entorno; no copia la configuración del endpoint en ejecución. Pasa la misma configuración explícita si quieres comprobar sus presupuestos. El cliente ejecuta servicios y efectos reales de la aplicación. El scope de llamada no implica rollback de base de datos ni aislamiento de singletons entre pruebas.

| Operación | Resultado |
| --- | --- |
| `await client.tool(name, arguments=None)` | Ejecuta `tools/call`; los argumentos omitidos se convierten en `{}`. |
| `await client.request(method, params=None, *, meta=None, request_id=1)` | Recopila un intercambio finito en `McpTestResponse`. |
| `client.stream(method, params=None, *, meta=None, request_id=1)` | Devuelve un iterador asíncrono; consúmelo con `async for` o `anext`, sin `await client.stream(...)`. |

El cliente añade versión y capacidades vacías en `_meta`. `meta` permite sustituir esos valores para probar negociación o errores; `request_id` acepta entero o string. Los fallos del protocolo pueden devolverse en `response.message` en lugar de lanzarse como excepciones Python.

`assertOk()` exige un resultado objeto y rechaza resultados ausentes, errores JSON-RPC y `isError=True`. `assertTextContains()` solo inspecciona bloques `type="text"` dentro del `result.content` de una herramienta; no recorre los `contents` de recursos ni los `messages` de prompts, y no demuestra éxito. Para esas operaciones, llama a `assertOk()` y comprueba los campos correspondientes en `response.message["result"]`. Ejecuta los helpers por separado: devuelven `None` y no se encadenan.

Lee `response.message` para obtener el último objeto que no sea notificación, o `{}` si no llegó ninguno. `response.notifications` es una tupla de mensajes con `method`, en orden de recepción.

### Cerrar una suscripción en la prueba

Añade la clase siguiente al mismo módulo y coloca sus tres imports al principio del archivo, junto a los existentes. El servidor anterior habilita `list_changed` para publicar la capacidad requerida. La prueba recibe el identificador inicial, no afirma que haya ocurrido un cambio del catálogo. El límite temporal evita una espera infinita y `aclosing` libera el productor y su scope al salir antes del final.

```python
import asyncio
from contextlib import aclosing

from orionis.mcp.protocol.constants import SUBSCRIPTION_ID


class TestGreetingSubscription(TestCase):
    """Verify bounded subscription consumption and cleanup."""

    async def testSubscriptionId(self) -> None:
        """
        Close a subscription after receiving its identifier.

        Returns
        -------
        None
            Verify the identifier and close the owned iterator.
        """
        client = await self.mcp(GreetingServer)
        async with asyncio.timeout(5), aclosing(
            client.stream(
                "subscriptions/listen",
                {"notifications": {"toolsListChanged": True}},
                request_id="watch-tools",
            ),
        ) as messages:
            first = await anext(messages)
            self.assertEqual(first["params"]["_meta"][SUBSCRIPTION_ID], "watch-tools")
```

Reutiliza el mismo cliente para operaciones que necesiten su bus de eventos en memoria. Dos instancias de `McpTestClient` no comparten suscripciones. No utilices `request()` para una escucha que permanece abierta: intentaría recopilarla hasta su finalización.

<a id="mcp-private-server-tests"></a>

## Comprobar un servidor privado sin HTTP

Después de guardar los dos [módulos privados de informes](/es/mcp/http-and-clients#mcp-authentication), añade este caso completo a los tests existentes. Utiliza deliberadamente el contexto invitado del cliente nativo; la metadata que declare usuario o rol no debe autenticarlo:

```python title="tests/mcp_docs/test_private_reports_access.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify that the private MCP server rejects unauthenticated test calls."""

from app.mcp.servers.private_reports_server import PrivateReportsServer
from orionis.test import TestCase


class TestPrivateReportsAccess(TestCase):
    """Check guest rejection without pretending to authenticate over HTTP."""

    async def testGuestCatalog(self) -> None:
        """Hide protected components from an unauthenticated listing.

        Returns
        -------
        None
            Assert that the real dispatcher exposes no tool to the guest.
        """
        client = await self.mcp(PrivateReportsServer)
        result = await client.request("tools/list")
        result.assertOk()
        self.assertEqual(result.message["result"]["tools"], [])

    async def testGuestCall(self) -> None:
        """Reject a direct call even when its tool name is known.

        Returns
        -------
        None
            Assert the protocol authorization error rather than a tool error.
        """
        client = await self.mcp(PrivateReportsServer)
        result = await client.tool("report-preview", {"label": "Daily report"})
        self.assertEqual(result.message["error"]["code"], -32602)
        self.assertEqual(result.message["error"]["message"], "Access denied")

    async def testMetadataDoesNotAuthenticate(self) -> None:
        """Ignore client-declared identity and roles as authentication proof.

        Returns
        -------
        None
            Assert rejection even when the client claims an administrative role.
        """
        client = await self.mcp(PrivateReportsServer)
        result = await client.request(
            "tools/call",
            {"name": "report-preview", "arguments": {"label": "Daily report"}},
            meta={"identity": "administrator", "roles": ["report-reviewer"]},
        )
        self.assertEqual(result.message["error"]["code"], -32602)
```

Ejecútalo desde la raíz de la aplicación con su entorno actual:

```shell
uv run orionis tests --start-dir tests/mcp_docs/test_private_reports_access.py --no-panel
```

Deben aprobarse tres casos. Los asserts comprueban JSON-RPC, no un estado HTTP: `self.mcp()` abre un scope independiente por llamada y utiliza directamente el dispatcher. No acepta cabeceras HTTP Bearer, cookies ni origen del navegador y no ejecuta middleware de autenticación de rutas. Para verificar credenciales PAT/JWT válidas, inválidas o expiradas, utiliza la [matriz HTTP](/es/mcp/http-and-clients#mcp-authentication-results) contra el endpoint real. Las pruebas unitarias positivas de permisos/roles pueden usar fixtures de test explícitamente confiables; `_meta` del cliente nunca es uno de ellos.

## Inspeccionar un servidor HTTP desde el navegador

Utiliza [Orionis MCP Inspector](https://inspector.orionis-framework.com/es/) para comprobar un endpoint HTTP publicado junto con tus pruebas dentro del proceso. El inspector se ejecuta íntegramente en tu navegador y envía peticiones directamente al endpoint que elijas, sin un proxy intermediario. Admite MCP `2026-07-28` stateless; no inicia procesos STDIO.

1. Publica tu servidor mediante el [transporte HTTP](/es/mcp/http-and-clients).
2. Configura `allowed_origins` de MCP para incluir `https://inspector.orionis-framework.com`. El núcleo `McpConfig` usa una lista vacía por defecto. Define la variable mostrada abajo o configura el campo en tu aplicación.
3. Configura [CORS HTTP](/es/http/middleware#cors-http) para permitir el mismo origen, `POST` y las cabeceras necesarias para tus peticiones, incluidas las cabeceras MCP y de autenticación cuando correspondan. El navegador gestiona el preflight `OPTIONS`; el servidor debe responderlo sin exigir las credenciales del POST.
4. Abre el inspector, introduce tu endpoint, configura la autenticación si corresponde y conecta para descubrir las capacidades del servidor.
5. Ejecuta **Ejecutar pruebas seguras** para obtener diagnósticos de protocolo y schemas, cobertura y latencia observada de las peticiones. Esta acción no invoca herramientas automáticamente. Ejecuta una herramienta manualmente solo después de revisar sus argumentos y posibles efectos.
6. Inspecciona los detalles de peticiones y respuestas y exporta un informe JSON, HTML o PDF generado localmente en el navegador.

Para seleccionar el inspector explícitamente mediante la variable de entorno compartida:

```dotenv
CORS_ALLOW_ORIGINS=["https://inspector.orionis-framework.com"]
```

Este valor reemplaza la lista predeterminada; incluye también los demás orígenes de navegador que necesites autorizar. Usa solo el origen, sin barra final ni ruta `/es/`, con independencia del idioma del inspector. CORS HTTP admite `"*"`, pero MCP rechaza ese comodín como configuración inválida. Un `[]` explícito rechaza toda petición MCP que incluya `Origin`; las peticiones sin esa cabecera siguen superando la comprobación de origen. Consulta [configuración MCP](/es/mcp/stdio-and-configuration) para los valores predeterminados y su validación.

Un error de red del navegador puede deberse a CORS, DNS, TLS u otro problema de conectividad; no demuestra que el servidor MCP sea inválido. Una petición cURL correcta tampoco verifica CORS. Revisa la cobertura y el estado de preparación para producción: **Sin verificar** significa que faltan evidencias, aunque algunas comprobaciones se hayan aprobado. La latencia del navegador incluye la red y el cliente, no solo el procesamiento del servidor.

### Comprueba el esqueleto Slim MCP

Ejecuta `uv run orionis mcp:list` desde la raíz de la aplicación y usa la URL HTTP de tu servidor con su prefijo. En el proyecto Slim MCP estándar, inícialo con `uv run orionis serve` e introduce `http://127.0.0.1:8000/mcp` si coincide con la dirección que muestra el servidor. Abrir la dirección en una pestaña envía GET y puede devolver `405`. Conecta desde el Inspector y comprueba el POST de `server/discover`.

Selecciona `echo`, introduce `{"message":"  Hello, Orionis!  "}` en los argumentos JSON, revisa el destino y confirma la llamada. En el inspector de peticiones, busca `tools/call` y comprueba que se conservan los dos espacios a cada lado del saludo. Abre el recurso `guide` con `docs://example/guide`. Prueba el prompt `greeting` con `{"name":"Ada"}` y espera `Greet Ada in a friendly way.`

Puedes compartir una dirección prellenada mediante `https://inspector.orionis-framework.com/es/?mcp=` seguida de la URL codificada una vez con `encodeURIComponent`. El destinatario debe iniciar la conexión manualmente. Evita incluir credenciales en enlaces y revisa los informes exportados para detectar datos privados.

## Referencia y siguientes pasos

[mcp.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/test/clients/mcp.py) · [case.py](https://github.com/orionis-framework/framework/blob/1.x/orionis/test/cases/case.py)

[Volver al índice de MCP](/es/mcp) · [Guía general de pruebas](/es/testing).
