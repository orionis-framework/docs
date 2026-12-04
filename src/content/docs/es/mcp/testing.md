---
title: "Probar herramientas MCP dentro del proceso"
description: "Prueba herramientas, inspecciona resultados y notificaciones JSON-RPC y lee suscripciones con el cliente de pruebas MCP dentro del proceso."
editUrl: true
lastUpdated: false
---

Guarda el módulo completo siguiente en `tests/integration/test_greeting_mcp.py` del proyecto generado (crea los directorios si hacen falta). La declaración de servidor es local a la prueba: no requiere añadir una ruta HTTP ni ejecutar otro servidor MCP.

El cliente MCP envía JSON-RPC codificado al dispatcher real y abre un scope nuevo por llamada. Es una prueba de integración del protocolo y del contenedor, sin sockets. No sustituye una prueba de un proxy HTTP, origen autorizado o transporte stdio. La declaración del servidor siguiente pertenece al módulo de prueba y se ejecuta bajo el runner de Orionis.

## Ejemplos

### Ejercitar una herramienta MCP real

```python
from orionis.mcp import McpResponse, Server, Tool
from orionis.schemas import Schema
from orionis.test import TestCase

class GreetingInput(Schema):
    name: str

class HelloTool(Tool[GreetingInput]):
    name = "hello"

    def handle(self, payload: GreetingInput) -> McpResponse:
        return McpResponse.text(f"Hello, {payload.name}")

class GreetingServer(Server):
    name = "greetings"
    tools = (HelloTool,)

class TestGreetingServer(TestCase):
    async def testHello(self) -> None:
        client = await self.mcp(GreetingServer)
        response = await client.tool("hello", {"name": "Ada"})
        response.assertOk()
        response.assertTextContains("Hello, Ada")
```

## Ejecutar e interpretar la prueba

```shell
uv run python -B reactor test --start-dir tests/integration --file-pattern "test_greeting_mcp.py"
```

El resultado esperado es una prueba aprobada y código de salida 0. `assertOk()` rechaza errores JSON-RPC y resultados de herramienta marcados `isError=True`; `assertTextContains()` comprueba el texto devuelto. El ejemplo devuelve `McpResponse.text(...)`. Para devolver varios contenidos o continuar tras solicitar datos al cliente, consulta [respuestas MCP](/es/mcp/responses-and-content) y [flujos avanzados](/es/mcp/advanced-workflows). Para probar una herramienta de tu aplicación, importa su servidor real en vez de declarar el servidor del ejemplo y llámala con entradas representativas.

`await client.request(method, params)` recopila un intercambio finito en un `McpTestResponse`. `params` vale `None` por defecto. Los argumentos de palabra clave `meta` (por defecto `None`) y `request_id` (por defecto `1`) permiten personalizar los metadatos y el identificador de la petición. Lee `response.message` para obtener el diccionario JSON-RPC final. Una respuesta correcta tiene `result`, un fallo del protocolo tiene `error` y `{}` indica que el intercambio terminó sin respuesta final. `response.notifications` es una tupla de notificaciones decodificadas en orden de recepción. Para una suscripción abierta, usa `async for message in client.stream(method, params)` y cierra el stream cuando la prueba haya observado el evento esperado.

Una herramienta puede devolver texto explicativo en un resultado de error. Por ejemplo, `McpResponse.error("No greeting available")` satisface `response.assertTextContains("No greeting")` y hace que `response.assertOk()` lance `AssertionError`. Usa ambas comprobaciones cuando la prueba requiera una operación exitosa con un texto específico.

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

## Referencia y próximos pasos

[mcp.py](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/test/clients/mcp.py) · [case.py](https://github.com/orionis-framework/framework/blob/v1.10.3/orionis/test/cases/case.py)

[MCP](/es/mcp) · [Pruebas de aplicaciones](/es/testing)
