---
title: "Ciclo de vida y recursos de aplicación"
description: "Creación, arranque de providers, readiness HTTP, callbacks de inicio y cierre y ejecución de comandos en Orionis."
editUrl: true
lastUpdated: false
---

El proyecto exporta una aplicación desde `bootstrap/app.py`. Ese archivo prepara la configuración y registra los servicios; el servidor HTTP o Reactor completa el arranque que necesita su runtime. Distinguir ambas etapas permite inicializar recursos asíncronos antes de atender solicitudes y cerrarlos en el momento adecuado.

Trabaja sobre la instancia existente. En controladores, comandos y servicios, recibe `IApplication` mediante inyección de dependencias; no construyas otra aplicación para consultar su estado.

<a id="creation"></a>

## 1. Construcción y creación

La llamada `Application(base_path=...)` inicializa el contenedor, valida la raíz y la versión mínima de Python, registra el instante inicial y prepara los estados internos. Todavía no carga la configuración de la aplicación.

`create() -> Self` realiza la creación síncrona una sola vez y devuelve la misma instancia:

```mermaid
flowchart TD
    A["Application: contenedor y raíz"] --> B["Opciones de bootstrap y callbacks"]
    B --> C["create: registrar IApplication"]
    C --> D{"¿Existe bootstrap compilado válido?"}
    D -- "No" --> E["Resolver rutas, configuración y providers; persistir si está habilitado"]
    D -- "Sí" --> F["Reutilizar metadatos recuperados por compile"]
    E --> G["Instantánea de bootstrap congelada"]
    F --> G
    G --> H["Aplicar zona horaria e idioma"]
    H --> I["Publicar servicios diferidos y registrar providers eager"]
    I --> J["Ejecutar boot síncrono y dejar pendiente el asíncrono"]
    J --> K["isCreated e isBooted = True"]
```

`compile()` puede recuperar una instantánea válida antes de `create()`; la creación reutiliza esos metadatos. La configuración compilada conserva metadatos, no instancias abiertas, tareas ni conexiones. Sus archivos, invalidación y alcance por proceso o despliegue se explican en [Directorios y caché de arranque](/es/application/paths-and-caching).

Los providers eager ejecutan `register()` durante `create()`. Si su `boot()` es síncrono también se ejecuta aquí; los métodos declarados `async def boot()` quedan pendientes hasta `boot()` o el startup de un runtime. Los providers deferred siguen resolviéndose cuando se solicita uno de sus servicios. Consulta [Providers y fachadas](/es/application/container/providers) para definirlos.

Las siguientes llamadas a `create()` devuelven la instancia sin repetir una creación completada. No convierten una configuración modificada en una nueva inicialización. `Application.current() -> Self | None` permite obtener la instancia existente sin construirla ni arrancarla; puede devolver una aplicación todavía sin crear, o `None` si no existe.

Adapta las declaraciones de `bootstrap/app.py` antes de su paso final de creación. Conserva las rutas y opciones que ya usa el proyecto.

```python
def configure_bootstrap(app):
    app.compile(path="storage/framework/bootstrap", invalidation_paths=["config", "routes"])
    app.withRouting(api="routes/api.py", health="/up")
    return app.create()
```

<a id="readiness"></a>

## 2. Creación, providers y preparación HTTP

Son propiedades de lectura; no se invocan con paréntesis:

| Propiedad | Tipo | Cuándo es verdadera |
|---|---|---|
| `isCreated` | `bool` | Terminó `create()`, incluida la configuración y el registro de servicios. |
| `isBooted` | `bool` | Alias del mismo estado de creación. No garantiza que los providers async hayan terminado. |
| `areProvidersBooted` | `bool` | La aplicación fue creada y no quedan providers eager async pendientes. No anticipa la carga de los deferred. |
| `isHttpReady` | `bool` | Los eager terminaron y se publicaron los dos manejadores del kernel HTTP, ASGI y RSGI. |
| `startAt` | `int` | Instante de construcción en nanosegundos desde Unix epoch; sirve para calcular duración del proceso. |

`isHttpReady` informa sobre la preparación del kernel. No comprueba sockets, conectividad de la base de datos, estado del balanceador ni salud de servicios externos. Tampoco se restablece automáticamente a `False` al cerrar el servidor; no lo utilices como señal de liveness de todo el despliegue.

Por ejemplo, este controlador consulta la aplicación que el framework ya registró:

Usa `AppInfoController` y la ruta del [ejemplo completo](/es/application#application-example); devuelve la preparación HTTP de la instancia real.

Regístralo como cualquier [controlador HTTP](/es/http/controllers). Este ejemplo muestra los estados internos; la ruta de health configurada mediante `withRouting(health=...)` tiene su propio tratamiento en el kernel.

```python
from orionis import Application

app = Application.current()
if app is not None:
    print(app.isCreated, app.areProvidersBooted)
```

```python
def test_registration(provider):
    provider.register()
    return provider.app.isCreated
```

<a id="headless-boot"></a>

## 3. Arrancar servicios sin servidor HTTP

Un comando nativo ya completa el arranque eager sin iniciar un servidor HTTP. Ejecuta `uv run orionis docs:application-info` del [ejemplo completo](/es/application#application-example): su handler recibe la aplicación con los proveedores eager listos. No añadas llamadas a `app.boot()` ni a `app.aclose()` dentro del comando para repetir o cerrar el ciclo que el CLI está administrando.

Para integrar Orionis en un host que no usa ni servidor ni CLI, existen estas APIs de propiedad headless:

```text
async boot() -> Self
async aclose() -> None
```

`boot()` asegura creación, espera proveedores eager y adquiere los recursos compartidos de HTTP saliente y observación de fallos para ese propietario. No construye kernels HTTP/CLI, ejecuta sus callbacks ni inicia el scheduler. El host que adquiere esa propiedad debe liberarla en su `finally` mediante `aclose()`; no transfieras esa responsabilidad a un controlador o servicio arbitrario.

`aclose()` libera la propiedad headless y, si es el último propietario, espera el trabajo supervisado y cierra recursos compartidos de observación. Otros runtimes conservan lo que aún poseen. No recorre todos los servicios para llamar a `close()`/`aclose()`, no ejecuta callbacks HTTP/CLI y no deshace la creación. Los recursos propios necesitan cierre explícito en su componente propietario.

El arranque eager asíncrono se coordina mediante un lock y respeta el orden de registro. Un proveedor fallido o cancelado permanece pendiente para un posible reintento: su inicialización debe tolerar una ejecución parcial. Consulta [proveedores](/es/application/container/providers) para un ejemplo completo dentro del bootstrap existente.

Utiliza este flujo solo en un proceso aislado que controle el arranque y el cierre. Los entornos HTTP y de consola ya gestionan esos pasos.

```python
async def read_from_host(app):
    await app.boot()
    try:
        return app.config("app.name")
    finally:
        await app.aclose()
```

<a id="lifespan-events"></a>

## 4. Callbacks de inicio y cierre

Los callbacks agregan comportamiento propio a los eventos de la aplicación. El proyecto incluye `bootstrap/lifespan.py` y llama a `register_lifespan_callbacks(app)` desde `bootstrap/app.py`.

La API real es:

```text
def on(
    self,
    lifespan: Lifespan,
    *callbacks: Callable[..., Any] | Callable[..., Awaitable[Any]],
    runtime: Runtime | None = None,
) -> Self:
    ...
```

| Argumento | Uso |
|---|---|
| `lifespan` | Miembro de `Lifespan`: `STARTUP` o `SHUTDOWN`. Una cadena suelta no reemplaza al enum. |
| `*callbacks` | Uno o varios callables. Se permiten funciones sync y async; se ejecutan con `await app.invoke(callback)`, con inyección de sus dependencias anotadas. |
| `runtime=None` | Callback global: participa tanto en eventos HTTP como CLI. |
| `runtime=Runtime.HTTP` | Solo participa en el ciclo del servidor HTTP, incluido WebSocket. |
| `runtime=Runtime.CLI` | Solo participa en las llamadas a `handleCommand()`. |

`on()` devuelve la aplicación. Rechaza un evento de tipo incorrecto con `TypeError`, la ausencia de callbacks con `ValueError` y un elemento no invocable con `TypeError`. Los callbacks deben poder almacenarse en un set. Usa funciones o instancias invocables compatibles con `invoke()`, no clases. `runtime=None` selecciona el grupo global; `Runtime.HTTP`/`Runtime.CLI` y las cadenas exactas `"http"`/`"cli"` son válidas. Un runtime desconocido lanza `ValueError`; otro tipo lanza `TypeError`.

<a id="lifespan-enums"></a>

### Eventos y runtimes disponibles

`from orionis.foundation.enums import Lifespan, Runtime`

| Enum | Miembros y valores |
|---|---|
| `Lifespan` | `STARTUP = "lifespan.startup"`, `SHUTDOWN = "lifespan.shutdown"`. |
| `Runtime` | `HTTP = "http"`, `CLI = "cli"`. |

Ambos son `StrEnum`. No existe un evento separado por petición o una variante de `Runtime` para MCP o WebSocket: su transporte determina qué runtime los atiende.

### Ejemplo con inyección en los callbacks

Guarda este módulo completo como `bootstrap/application_events.py`. En la función de registro existente de `bootstrap/lifespan.py`, importa `register_application_events` desde ese módulo y añade `register_application_events(app)` conservando todos los callbacks actuales:

```python
"""Register additional lifecycle diagnostics without replacing existing callbacks."""

from orionis.foundation.contracts.application import IApplication
from orionis.foundation.enums import Lifespan, Runtime
from orionis.logging.contracts.logger import ILogger


async def on_docs_http_startup(app: IApplication, logger: ILogger) -> None:
    """Record HTTP startup before kernel publication.

    Parameters
    ----------
    app : IApplication
        Application whose eager providers have completed startup.
    logger : ILogger
        Configured application logger.

    Returns
    -------
    None
        Record the public application name without assuming HTTP readiness.
    """
    message = f"application-docs: HTTP starting {app.config('app.name')}"
    logger.info(message)


async def on_docs_http_shutdown(logger: ILogger) -> None:
    """Record HTTP shutdown through the still-owned logging service.

    Parameters
    ----------
    logger : ILogger
        Configured application logger available before runtime cleanup.

    Returns
    -------
    None
        Record completion of this diagnostic callback.
    """
    logger.info("application-docs: HTTP shutdown callback")


async def on_docs_cli_startup(logger: ILogger) -> None:
    """Record startup of the CLI lifecycle.

    Parameters
    ----------
    logger : ILogger
        Configured application logger.

    Returns
    -------
    None
        Record the event without writing to protocol stdout.
    """
    logger.info("application-docs: CLI startup callback")


async def on_docs_cli_shutdown(logger: ILogger) -> None:
    """Record shutdown of the CLI lifecycle.

    Parameters
    ----------
    logger : ILogger
        Configured application logger available before cleanup.

    Returns
    -------
    None
        Record completion of this diagnostic callback.
    """
    logger.info("application-docs: CLI shutdown callback")


def register_application_events(app: IApplication) -> None:
    """Add diagnostics to the existing application's HTTP and CLI events.

    Parameters
    ----------
    app : IApplication
        Application already configured by the project bootstrap.

    Returns
    -------
    None
        Register callbacks without invoking them or replacing earlier ones.
    """
    app.on(Lifespan.STARTUP, on_docs_http_startup, runtime=Runtime.HTTP)
    app.on(Lifespan.SHUTDOWN, on_docs_http_shutdown, runtime=Runtime.HTTP)
    app.on(Lifespan.STARTUP, on_docs_cli_startup, runtime=Runtime.CLI)
    app.on(Lifespan.SHUTDOWN, on_docs_cli_shutdown, runtime=Runtime.CLI)
```

El registro no ejecuta la función. La dependencia `app` se resuelve cuando ocurre el evento. Los callbacks se mantienen en memoria y no se recuperan del JSON compilado: el módulo de bootstrap debe volver a registrarlos en cada proceso.

Puedes registrar callbacks después de `create()`; ese método no bloquea `on()`. Deben estar registrados antes del evento que quieres observar. Agregar uno después del startup no reproduce el evento anterior.

```python
async def run_callback(app, callback):
    return await app.invoke(callback)
```

<a id="callback-order"></a>

### Orden y deduplicación

El framework une el conjunto global con el del runtime y ejecuta sus elementos secuencialmente. **El orden de registro no está garantizado**, ni entre callbacks globales y específicos ni dentro de un mismo grupo. Registrar la misma función en ambos grupos hace que se ejecute una sola vez en ese evento.

Si dos operaciones dependen entre sí, escribe su secuencia dentro de un único callback. No supongas que los callbacks de cierre se ejecutan en el orden inverso a los de inicio. El registro conserva las funciones originales; `app.invoke()` no proporciona un mecanismo de entrada/salida para callbacks generator ni async generator: para lógica asíncrona usa `async def` y un cierre explícito en `SHUTDOWN`.

<a id="http-startup"></a>

## 5. Ciclo del servidor HTTP

En ASGI, el servidor envía el evento de startup; en RSGI llama al hook de inicialización. Ambos llegan al mismo proceso:

```mermaid
flowchart TD
    A["Startup del servidor"] --> B["Esperar providers eager async"]
    B --> C["Inicio del generador de presentación"]
    C --> D["Callbacks globales y HTTP mediante invoke"]
    D --> E["Construir y arrancar KernelHTTP una vez"]
    E --> F["Publicar handleASGI y handleRSGI"]
    F --> G["Finalizar presentación de startup"]
    G --> H["Confirmar startup al servidor"]
    H --> I["Peticiones HTTP y conexiones WebSocket"]
    I --> J["Shutdown del servidor"]
    J --> K["Presentación previa de cierre"]
    K --> L["Callbacks globales y HTTP de cierre"]
    L --> M["Resumen de duración; confirmar cierre"]
```

Los callbacks de startup se ejecutan antes de construir el kernel HTTP. Este carga rutas, prepara handlers y middleware, crea adaptadores y registra sus cierres internos cuando corresponden. Solo después se publican los manejadores de ambos protocolos. Los callbacks pueden consumir servicios registrados, pero no deben asumir que el kernel ya está preparado en ese momento.

Si llega una petición antes de haber pasado por lifespan, el despacho puede inicializar el kernel bajo demanda. Esta ruta no reproduce los callbacks de startup HTTP; usa un servidor que gestione correctamente el ciclo de vida. Consulta [Puntos de entrada ASGI y RSGI](/es/application/server-entrypoints).

El kernel mantiene un ámbito por petición HTTP y por conexión WebSocket. La petición HTTP conserva su ámbito durante la generación y transmisión de la respuesta; su `Request` se cierra en `finally`. Una conexión WebSocket conserva el suyo durante la conexión y cierra el socket al terminar. Las solicitudes rechazadas anticipadamente por políticas o capacidad pueden finalizar antes de abrir un scope. Los detalles están en [Scopes y concurrencia](/es/application/container/scopes-and-concurrency).

Durante el shutdown HTTP, el kernel registra la cancelación y espera cooperativa de conexiones WebSocket activas cuando existen rutas de ese tipo. La espera de limpieza está limitada a cinco segundos. Otros recursos del framework pueden registrar sus propios callbacks; esto no equivale a cerrar automáticamente todos los servicios del contenedor.

<a id="cli-lifecycle"></a>

## 6. Ciclo de una ejecución CLI

El punto de entrada `uv run orionis` carga la aplicación existente desde el `bootstrap.app` del proyecto y despacha sus argumentos mediante `app.handleCommand(...)` en el loop administrado por el framework. El método público es:

```text
async def handleCommand(self, args: list[str] | None = None) -> int:
    ...
```

```mermaid
flowchart TD
    A["orionis: importar bootstrap.app"] --> B["handleCommand: reservar salida de protocolo si aplica"]
    B --> C["Construir y boot del kernel CLI si falta"]
    C --> D["Startup CLI: providers eager pendientes"]
    D --> E["Callbacks globales y CLI de inicio"]
    E --> F["KernelCLI selecciona comando"]
    F --> G["Reactor: scope aislado y ejecución"]
    G --> H["Salir del scope del comando"]
    H --> I["finally: callbacks globales y CLI de cierre"]
    I --> J["Devolver código de salida"]
```

El boot del kernel CLI sucede antes del startup CLI. Ese kernel obtiene Reactor; después se completan los providers eager pendientes y los callbacks de inicio. Reactor abre el ámbito aislado del comando al ejecutarlo. En llamadas repetidas a `handleCommand()`, el kernel se reutiliza pero los eventos de inicio y cierre se repiten.

El `finally` de cierre comienza después de que el startup CLI terminó correctamente. Si falla la construcción del kernel o un callback de startup, no se entra en ese `finally`. Si el comando lanza una excepción durante su ejecución, se intenta shutdown. Un error secundario de cierre se observa sin reemplazar la excepción original. Si la ejecución terminó normalmente, un fallo de cierre se propaga en lugar de devolver el código del comando. Cada comando concurrente mantiene su propio propietario del runtime; los recursos de logging se cierran al terminar el último propietario.

Para invocar un comando desde otro componente, normalmente utiliza [Reactor](/es/console/reactor-and-injection). `Reactor.call()` ejecuta el comando con su scope; no reproduce los callbacks de aplicación de `handleCommand()`.

Utiliza este flujo solo en un proceso aislado que controle el arranque y el cierre. Los entornos HTTP y de consola ya gestionan esos pasos.

```python
async def list_commands(app):
    return await app.handleCommand(["list"])
```

```python
async def inspect_cli(reactor):
    return await reactor.call("list")
```

<a id="failures-and-ownership"></a>

## 7. Fallos, concurrencia y propiedad de los recursos

Un fallo al cargar configuración, registrar providers o ejecutar su boot se propaga. Un eager async fallido queda pendiente. Un callback de startup fallido detiene los restantes callbacks de inicio. Shutdown intenta todos los callbacks después de fallos ordinarios y conserva el primer error para propagarlo. No hay una reversión automática de los recursos que otros callbacks ya abrieron.

En ASGI, una excepción ordinaria del startup/shutdown produce el mensaje `lifespan.startup.failed` o `lifespan.shutdown.failed` y termina ese bucle de lifespan. Las cancelaciones no se convierten en esos mensajes de excepción ordinaria. En RSGI, los hooks propagan el error al servidor. Los estados de readiness solo se publican cuando termina la preparación correspondiente.

La inicialización de cada kernel y el boot pendiente de providers tienen bloqueos asíncronos para coordinar tareas concurrentes dentro del event loop del worker. Estos bloqueos no hacen thread-safe toda la aplicación ni sincronizan procesos diferentes. Los callbacks no tienen una garantía general de ejecución única entre varias llamadas concurrentes al lifecycle; no utilices `handleCommand()` concurrentemente como si fuera un mutex de recursos de aplicación.

Para recursos propios:

- Abre y cierra el recurso desde callbacks o desde el componente que sea su propietario, con dependencias inyectadas y una estrategia de recuperación si el startup queda incompleto.
- Usa `try/finally` dentro de una tarea o un handler cuando la duración del recurso sea la de esa operación.
- No dependas del shutdown para persistir datos imprescindibles ante una terminación forzada del proceso.
- Un singleton del contenedor no implica cierre automático de su método `close()`/`aclose()`. El final del scope elimina sus referencias de ese contexto; el cierre de recursos es una responsabilidad explícita.

La presentación incorporada del startup/shutdown se explica en [Puntos de entrada](/es/application/server-entrypoints#lifespan-presentation). La configuración inicial se detalla en [Opciones de bootstrap](/es/application/bootstrap) y la API de consulta en [Referencia de aplicación](/es/application/api).

```python
def count_rows(stream):
    try:
        return sum(1 for row in stream if row.strip())
    finally:
        stream.close()
```
