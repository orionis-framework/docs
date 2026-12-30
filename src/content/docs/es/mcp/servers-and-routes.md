---
title: "Servidores y rutas"
description: "Crea servidores MCP, registra varios endpoints y handles, y organiza sus componentes con los generadores de Orionis."
editUrl: true
lastUpdated: false
---

Un servidor MCP es una declaración de las herramientas, recursos y prompts que tu aplicación ofrece a un cliente. Orionis compila esa declaración y la publica mediante HTTP o STDIO. El servidor no ejecuta un modelo de lenguaje: el cliente descubre sus capacidades y decide qué operaciones solicitar.

## Crear la declaración del servidor

Amplía la declaración `Server` que tu aplicación ya publica. Cuando necesites otra declaración y su módulo de destino esté libre, este generador es una ayuda opcional dentro del mismo proyecto:

```bash
uv run orionis make:mcp-server demo
```

El comando crea `app/mcp/servers/demo_server.py` con la clase `DemoServer`. Este es el contenido de la plantilla:

```python
from orionis.mcp import Server

class DemoServer(Server):
    """Expose application tools, resources and prompts through MCP."""

    name = "DemoServer"
    version = "1.0.0"
    instructions = "Describe the capabilities of this server."
    tools = ()
    resources = ()
    prompts = ()
```

`name` identifica la implementación ante el cliente; `version` es la versión de **tu servidor**, no la revisión del protocolo MCP. `instructions` explica cómo utilizar sus capacidades. Las tuplas reciben clases de componentes, no instancias ni rutas de importación en strings. Generar el archivo no lo registra automáticamente.

El argumento `name` es obligatorio. No hay flags propios de este generador para transportes, autenticación o sobrescritura; `-h`/`--help` muestra su ayuda. Los otros generadores comparten estas reglas:

| Comando | Destino predeterminado | Sufijo de clase y archivo |
| --- | --- | --- |
| `make:mcp-server demo` | `app/mcp/servers/demo_server.py` | `DemoServer` / `_server.py` |
| `make:mcp-tool greet` | `app/mcp/tools/greet_tool.py` | `GreetTool` / `_tool.py` |
| `make:mcp-resource greeting` | `app/mcp/resources/greeting_resource.py` | `GreetingResource` / `_resource.py` |
| `make:mcp-prompt greeting` | `app/mcp/prompts/greeting_prompt.py` | `GreetingPrompt` / `_prompt.py` |

Los destinos corresponden a las rutas de aplicación configuradas para MCP. Para subdirectorios se acepta, por ejemplo, `make:mcp-tool support/find_ticket`: crea `app/mcp/tools/support/find_ticket_tool.py` y `FindTicketTool`. Los directorios se crean automáticamente. El archivo se escribe en minúsculas y la clase se forma a partir de las palabras separadas por `_`; un nombre CamelCase no se convierte automáticamente a snake_case. Si el nombre ya termina con el sufijo correspondiente, no se añade dos veces. No se aceptan rutas absolutas, segmentos vacíos, `.` ni `..`, ni componentes incompatibles con un nombre de módulo. Un archivo existente produce un error y se conserva; no existe `--force`.

<a id="primera-aplicación-mcp-completa"></a>

## Un servidor de saludos completo dentro de la aplicación

La declaración completa siguiente reúne los componentes de saludo en un módulo. Utilízala en un módulo de ejemplo nuevo y aún sin uso, o integra las clases en tus módulos MCP existentes. Conserva los demás componentes, claves de registro y políticas de acceso; no reemplaces un archivo que ya publica operaciones de negocio.

```python
from orionis.mcp import McpResponse, Prompt, PromptArgument, Resource, Server, Tool
from orionis.schemas import Schema


class GreetInput(Schema):
    """Declare the name supplied by the client."""

    name: str


class GreetTool(Tool[GreetInput, str]):
    """Return a typed greeting."""

    name = "greet"
    description = "Return a greeting."

    async def handle(self, payload: GreetInput) -> McpResponse:
        """
        Greet the person identified by the validated payload.

        Parameters
        ----------
        payload : GreetInput
            Validated name supplied by the client.

        Returns
        -------
        McpResponse
            Greeting matching the declared string output.
        """
        return McpResponse.structured(f"Hello, {payload.name}!")


class GreetingResource(Resource):
    """Expose a greeting through a URI template."""

    name = "greeting"
    uri_template = "demo://greetings/{name}"
    mime_type = "text/plain"

    async def handle(self, name: str) -> McpResponse:
        """
        Read the greeting selected by the URI.

        Parameters
        ----------
        name : str
            Name extracted from the resource URI.

        Returns
        -------
        McpResponse
            Text content for the requested resource.
        """
        return McpResponse.text(f"Hello, {name}!")


class GreetingPrompt(Prompt):
    """Build a reusable greeting instruction."""

    name = "greeting"
    arguments = (PromptArgument(name="name", required=True),)

    async def handle(self, name: str) -> McpResponse:
        """
        Build a user message for the requested name.

        Parameters
        ----------
        name : str
            Required argument supplied by the client.

        Returns
        -------
        McpResponse
            User message containing the greeting instruction.
        """
        return McpResponse.text(f"Greet {name} in a friendly way.").asUser()


class DemoServer(Server):
    """Publish the greeting tool, resource and prompt."""

    name = "Demo"
    instructions = "Use the greeting components to welcome a user."
    tools = (GreetTool,)
    resources = (GreetingResource,)
    prompts = (GreetingPrompt,)
```

La herramienta `greet` recibe `{"name": "Ada"}` y devuelve el valor JSON `"Hello, Ada!"`. El recurso se lee mediante `demo://greetings/Ada`. El prompt `greeting` produce un mensaje de usuario que pide saludar a Ada. Los nombres de herramientas, recursos y prompts pertenecen a catálogos distintos.

### Registrar el servidor

En `routes/ai.py`:

```python
from app.mcp.servers.demo_server import DemoServer
from orionis.support.facades import Mcp

Mcp.web("/mcp/demo", DemoServer)
Mcp.local("demo", DemoServer)
```

En la configuración existente de `bootstrap/app.py`, incluye `ai="routes/ai.py"` en `app.withRouting(...)`, antes de `app.create()`. Conserva los demás argumentos que ya utilice tu aplicación. El registro mínimo es:

```python
app.withRouting(
    ai="routes/ai.py",
)
```

`Mcp.web()` crea una ruta **POST** con semántica API y devuelve una ruta fluida. `Mcp.local()` registra un handle STDIO y no crea una URL. Importa siempre `Mcp` desde `orionis.support.facades`. El mecanismo de registro MCP es `Mcp.web()`, no un método `Route.mcp`.

Durante el arranque, el proveedor MCP ejecuta `Mcp.finalizeRoutes()` a través del gestor para indexar las rutas finales con los prefijos de grupo aplicados. Cada endpoint HTTP normalizado debe ser fijo y único. Si dos declaraciones acaban en la misma ruta, corrige el registro antes de servir peticiones. Esta operación corresponde a la configuración de rutas. Los handlers habituales pueden usar el [despacho integrado](/es/mcp/http-and-clients#mcp-dispatch).

Utiliza el archivo AI que ya carga el bootstrap de tu aplicación; Slim MCP suele utilizar `routes/ai.py`. Solo si realmente falta ese contexto y la aplicación necesita registrar MCP, el helper opcional `bootstrap:ai` puede conectarlo. Conserva los transportes y declaraciones de servidor existentes.

En HTTP, el proceso existente de la aplicación atiende la ruta MCP registrada tras su recarga habitual. Utiliza su origen y endpoint actuales, con el prefijo de despliegue correspondiente. [HTTP y clientes](/es/mcp/http-and-clients) ofrece comprobaciones opcionales con las cabeceras y JSON-RPC necesarios; abrir una URL MCP con GET del navegador no lista herramientas.

Para STDIO, utiliza `uv run orionis mcp:start demo`. El cliente debe lanzar el proceso desde la raíz de la aplicación y comunicarse por su entrada y salida estándar; consulta [STDIO y configuración](/es/mcp/stdio-and-configuration).

Integra el ejemplo en los pasos correspondientes del arranque existente. Conserva los demás ajustes y una sola llamada de creación de la aplicación.

```python
from orionis.foundation.contracts.application import IApplication


def configure_bootstrap(app: IApplication):
    app.withRouting(ai="routes/ai.py")
    return app.create()
```

En una prueba de rutas aislada, finaliza las rutas tras registrar todos los grupos. El arranque normal lo hace automáticamente.

```python
from orionis.support.facades import Mcp


def finalize_test_routes():
    Mcp.finalizeRoutes()
    return Mcp.servers()
```

### Proteger un servidor HTTP registrado

`Mcp.web()` no exige credenciales automáticamente. En el registro actual, selecciona `.authGuard("token")` y `AuthenticateTokenMiddleware` para PAT, o `.authGuard("jwt")` y `AuthenticateJwtMiddleware` para un perfil JWT habilitado. No dupliques la ruta ni reemplaces el guard global de la aplicación. El [ejemplo completo de servidor privado](/es/mcp/http-and-clients#mcp-authentication) también comprueba permisos dentro de los tres tipos de primitivas. La política del middleware HTTP no se transfiere a `Mcp.local()`.

Sustituye el registro web anterior si el endpoint requiere un token.

```python
from app.mcp.servers.demo_server import DemoServer
from orionis.support.facades import Mcp
from orionis.auth.middleware import AuthenticateTokenMiddleware

Mcp.web("/mcp/demo", DemoServer).authGuard("token").middleware(AuthenticateTokenMiddleware)
```

## Varios servidores en la misma aplicación

Cada endpoint o handle se vincula explícitamente a una clase `Server`. Para añadir otro catálogo, crea `app/mcp/servers/support_server.py`:

```python
from app.mcp.servers.demo_server import GreetTool
from orionis.mcp import Server


class SupportServer(Server):
    """Publish the greeting tool for support clients."""

    name = "Support"
    instructions = "Welcome users contacting support."
    tools = (GreetTool,)
```

El siguiente bloque muestra el inventario resultante cuando se necesitan ambos servidores. Conserva los registros existentes de `DemoServer` una sola vez y añade únicamente las entradas de `SupportServer` que falten al archivo AI configurado, tras comprobar que sus rutas, nombres y handles estén libres. Conserva los demás registros y middleware de acceso de la aplicación:

```python
from app.mcp.servers.demo_server import DemoServer
from app.mcp.servers.support_server import SupportServer
from orionis.support.facades import Mcp

Mcp.web("/mcp/demo", DemoServer).name("mcp.demo")
Mcp.web("/mcp/support", SupportServer).name("mcp.support")

Mcp.local("demo", DemoServer)
Mcp.local("support", SupportServer)
```

`/mcp/demo` publica los tres componentes del ejemplo y `/mcp/support` solo la herramienta. Las etiquetas `DEMO_MCP` y `SUPPORT_MCP` de un cliente no tienen que coincidir con `Server.name` ni con un handle STDIO. Reutilizar una clase de herramienta en servidores distintos está permitido; cada servidor conserva su catálogo y contexto. `demo` y `support` son handles locales independientes de las URLs HTTP.

Los endpoints deben ser rutas fijas: no admiten parámetros `{...}`, query strings ni fragmentos. Para separar servidores utiliza `/mcp/demo` y `/mcp/support`, por ejemplo, en lugar de un endpoint parametrizado `/mcp/{server}`. Una dirección HTTP duplicada o un handle STDIO repetido falla al registrar. Los handles tienen entre 1 y 128 caracteres, comienzan con letra o dígito y solo admiten letras, dígitos, puntos, `_` y `-`.

Separar los registros por dominio es opcional. Si la aplicación necesita esa organización, mueve cada declaración una sola vez a su archivo de destino y actualiza la llamada existente a `withRouting()`. La siguiente lista ilustra esos dos destinos; conserva los demás archivos AI y argumentos de enrutamiento que ya utiliza la aplicación:

```python
app.withRouting(
    ai=["routes/mcp/demo.py", "routes/mcp/support.py"],
)
```

Cada archivo debe importar sus clases y registrar sus propios servidores. Retira las declaraciones trasladadas de su módulo anterior para evitar registrarlas dos veces. Crear el directorio no registra su contenido por descubrimiento automático: la lista de `withRouting()` determina qué módulos se cargan.

## Comprobar el registro y organizar componentes

Estos comandos de inventario son comprobaciones opcionales de los registros existentes de la aplicación:

```bash
uv run orionis mcp:list
uv run orionis route:list
```

`mcp:list` muestra transporte, endpoint o handle y clase del servidor; no inicia transportes ni lista las herramientas internas. `route:list` permite revisar las rutas HTTP, incluidos los POST MCP. Los handles STDIO solo aparecen en el inventario MCP. También puedes consultar `--help` en cada comando.

Cuando separes el ejemplo, coloca cada clase en el archivo del componente indicado por su generador y actualiza la declaración:

```python
from app.mcp.prompts.greeting_prompt import GreetingPrompt
from app.mcp.resources.greeting_resource import GreetingResource
from app.mcp.tools.greet_tool import GreetTool
from orionis.mcp import Server


class DemoServer(Server):
    """Assemble greeting components from their own modules."""

    name = "Demo"
    instructions = "Use the greeting components to welcome a user."
    tools = (GreetTool,)
    resources = (GreetingResource,)
    prompts = (GreetingPrompt,)
```

`GreetInput` puede permanecer junto a `GreetTool`. Las guías de [Tools](/es/mcp/tools), [Resources](/es/mcp/resources) y [Prompts](/es/mcp/prompts) desarrollan esos archivos, sus hooks y sus contratos. No dupliques las declaraciones del ejemplo de un solo archivo y la organización separada en el mismo servidor.

Para integraciones que necesitan el inventario, `Mcp.servers()` devuelve de forma síncrona una tupla de entradas `(transporte, dirección, clase_del_servidor)`. `Mcp.getWebServer(path)` y `Mcp.getLocalServer(name)` devuelven metadatos compilados y producen `KeyError` si el registro no existe. El framework gestiona el dispatch, el transporte y su apagado mediante el ciclo de vida de la aplicación.

```python
from orionis.support.facades import Mcp


def server_inventory():
    return Mcp.servers(), Mcp.getWebServer("/mcp/demo"), Mcp.getLocalServer("demo")
```

## Ciclo de vida del servidor y de cada llamada

```mermaid
flowchart TD
    accTitle: Registro y ciclo de vida de una llamada MCP
    accDescr: La aplicación compila servidores, recibe peticiones y ejecuta componentes dentro de un scope que conserva durante los streams.
    A["Arranque"] --> B["Cargar routes/ai.py"]
    B --> C["Compilar Server y contratos"]
    C --> D["Registrar endpoint o handle"]
    D --> E["Petición MCP"]
    E --> F["Scope y contexto"]
    F --> G["Construir componente y comprobar acceso"]
    G --> H["Validar argumentos e invocar"]
    H --> I["Normalizar respuesta"]
    I --> J["Cerrar scope"]
```

El manager compila una vez por clase de servidor y por instancia de aplicación. Valida nombres, URIs, contratos y metadata, y conserva catálogos inmutables. El dispatcher resuelve los componentes mediante el contenedor en el scope de cada operación; conserva el ciclo de vida normal de las dependencias que hayas registrado. El kernel HTTP, el transporte STDIO o el cliente de pruebas abre ese scope antes del dispatch. El dispatcher evalúa `shouldRegister()` y `authorize()` cuando existen, valida los argumentos e invoca el handler. Una llamada con stream mantiene su scope hasta terminar o cancelarse.

También se construyen componentes al evaluar su visibilidad en los listados. Por ello, los constructores deben preparar colaboradores y evitar efectos de negocio como enviar correos o escribir registros de dominio.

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

### Servicios en el constructor y en el método

La inyección corresponde a las clases `Tool`, `Resource` y `Prompt`, tanto en `handle()` como en sus hooks tipados. `Server` es la declaración estática que los agrupa. Consulta el [ejemplo completo de inyección](/es/mcp/tools#servicios-en-el-constructor-y-en-el-método); también muestra la variante para recursos y prompts. `McpRequest` representa la llamada MCP; una dependencia HTTP `Request` solo está disponible en el transporte HTTP.

## Metadata y capacidades del servidor

| Atributo | Propósito |
| --- | --- |
| `name`, `version` | Nombre y versión de la implementación; ambos deben ser no vacíos. |
| `title`, `description`, `website_url`, `icons` | Presentación del servidor. Los iconos son declaraciones `Icon`; sus fuentes admiten HTTPS o URI `data:`. |
| `instructions` | Instrucciones de uso entregadas durante el descubrimiento. |
| `tools`, `resources`, `prompts` | Tuplas de clases que forman los catálogos. `tools` también admite grupos `ToolCatalog`, descritos en flujos avanzados. |
| `list_changed = False` | Habilita el anuncio de cambios de los catálogos presentes cuando se cambia a `True`. No detecta cambios de datos automáticamente. |
| `resource_subscriptions = False` | Habilita suscripciones a recursos cuando se cambia a `True`. Requiere publicar las notificaciones correspondientes. |
| `cache` | `CacheHint()` predeterminado: TTL cero y ámbito privado. Declara frescura al cliente; no implementa una caché de resultados en el servidor. |
| `extensions` | Declaraciones explícitas `McpExtension`; no se habilitan extensiones arbitrarias por recibir sus nombres del cliente. |

Solo se anuncian capacidades respaldadas por los componentes registrados. Un método `complete()` en un recurso o prompt habilita completions. Las notificaciones, extensiones y catálogos agrupados se explican en [flujos avanzados](/es/mcp/advanced-workflows).

Usa una solicitud de autocompletado con el recurso de la guía de recursos.

```python
from orionis.mcp import McpRequest
from app.mcp.resources.greeting_resource import GreetingResource


def suggest_names(request: McpRequest):
    return GreetingResource().complete(request)
```
