---
title: "Configurar bootstrap/app.py"
description: "Constructor, compile, callbacks, rutas, proveedores, middleware, scheduler y todos los setters withConfig."
editUrl: true
lastUpdated: false
---

Edita el `bootstrap/app.py` existente. Su instancia `app` y el `app.create()` final ya pertenecen al proyecto; coloca los registros siguientes entre ambos. Conserva las rutas, proveedores, handler, scheduler y rutas vigiladas del proyecto. El servidor y Reactor cargan ese bootstrap en sus respectivos procesos.

<a id="bootstrap-order"></a>
## Orden del archivo

El proyecto distribuido construye la aplicación, activa opcionalmente compilación, registra callbacks de lifespan, define rutas, selecciona scheduler y handler, declara proveedores y middleware, y llama a `create()`.

Los métodos `with...` devuelven `Self`. Llama a `compile()` por separado porque devuelve `None`. Una instantánea válida restaura el bootstrap y la mayoría de los registros reutiliza los valores guardados. Orionis [vuelve a comprobar las declaraciones de página](/es/application/paths-and-caching#compiled-pages) durante `create()`. Cambiar un registro congelado en un arranque en frío produce `RuntimeError`.

Los callbacks `on()` permanecen en memoria y no se serializan. Regístralos antes de su evento; el código no exige que sea antes de `create()`.

<a id="bootstrap-construction"></a>
## Constructor y raíz

Conserva la instancia y la raíz explícita del proyecto. `app.basePath` expone la raíz resuelta; las rutas de texto relativas de estos registros usan esa raíz. La instancia se conserva por clase concreta y proceso. Consulta sus propiedades en [IApplication](/es/application/api#application-construction).

Los bloques Python de esta página son cambios dentro del bootstrap existente, donde `app` ya está definida. Combínalos con los registros del archivo antes de su `app.create()` final.

<a id="bootstrap-compile"></a>
## compile(): persistencia

```text
compile(path: str | None = None,
        invalidation_paths: list[str] | None = None) -> None
```

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Configure compilation inside the existing bootstrap."""

# Edit the existing compile() call in bootstrap/app.py, before app.create().
app.compile(
    path="storage/framework/bootstrap",
    invalidation_paths=[
        "app",
        "bootstrap",
        "config",
        "database/factories",
        "database/migrations",
        "database/schemas",
        "database/seeders",
        "resources",
        "routes",
        ".env",
    ],
)
```

Esta es la llamada existente del esqueleto Blank. Conserva los demás inputs utilizados por tu proyecto. Al omitir la ruta, usa `<basePath>/storage/framework/cache`; el esqueleto selecciona `storage/framework/bootstrap`. La compilación crea el directorio de caché. Los directorios existentes aportan `*.py` recursivos; incluye `.env` y otros archivos no Python explícitamente. Ignora los inputs inexistentes al registrarlos.

`app.compiled` indica que la caché está habilitada, incluso ante un miss; `app.compiledPath` identifica el directorio resuelto. Las propiedades de rutas de invalidación exponen los inputs registrados. Siempre se vigilan los registros nativos de rutas, configuración y proveedores. Un artefacto `config` válido se restaura y confirma inmediatamente, antes de los setters posteriores; estos conservan sus valores. Los callbacks deben registrarse en cada proceso.

[Directorios y caché](/es/application/paths-and-caching) explica alcance e invalidación. [Entorno](/es/environment/compiled-configuration) detalla la persistencia JSON y los cambios de variables del proceso.

<a id="bootstrap-on"></a>
## on(): callbacks

```text
on(lifespan: Lifespan, *callbacks: Callable[..., Any] |
   Callable[..., Awaitable[Any]], runtime: Runtime | None = None) -> Self
```

Acepta `Lifespan.STARTUP` y `Lifespan.SHUTDOWN`; `Runtime.HTTP`, `Runtime.CLI` o `None` para ambos. Exige al menos un callable. Un evento o callback incompatible produce `TypeError`; ningún callback, `ValueError`. Un runtime de texto desconocido produce `ValueError`; otro tipo de runtime produce `TypeError`. Utiliza los enums de runtime.

```python
# ruff: noqa: F821, S101
# Use the app already defined in the existing bootstrap/app.py.
# Keep assertions in documentation verification commands and test helpers.
"""Register a callback on the existing application."""

from orionis.foundation.contracts.application import IApplication
from orionis.foundation.enums import Lifespan, Runtime


async def verify_http_settings(app: IApplication) -> None:
    """Check resolved identity during HTTP startup.

    Parameters
    ----------
    app : IApplication
        Existing application injected into the lifespan callback.

    Returns
    -------
    None
        Complete the configured identity assertion.
    """
    assert isinstance(app.config("app.name"), str)


app.on(Lifespan.STARTUP, verify_http_settings, runtime=Runtime.HTTP)
```

Se invocan mediante DI y se almacenan en conjuntos: el orden no está garantizado y un mismo callable no se duplica dentro del conjunto. [Ciclo de vida](/es/application/lifecycle) explica su ejecución y los errores.

<a id="bootstrap-routing"></a>
## withRouting(): todos los contextos

```text
withRouting(
    api: str | list[str] | None = None,
    web: str | list[str] | None = None,
    console: str | list[str] | None = None,
    health: str | None = None,
    ai: str | list[str] | None = None,
    *,
    websocket: str | list[str] | None = None,
    docs: str | None = None,
    inertia: str | list[str] | None = None,
) -> Self
```

| Argumento | Propósito |
|---|---|
| `api` | Archivos de rutas HTTP sin el estado web predeterminado. |
| `web` | Archivos de rutas HTTP con su capa web. |
| `console` | Registros de comandos por rutas de Reactor. |
| `ai` | Archivos de registros MCP. |
| `websocket` | Rutas WebSocket y Realtime; solo por nombre. |
| `docs` | URL opcional de [Swagger UI](/es/openapi). |
| `inertia` | [Archivos de rutas de página](/es/inertia/configuration), solo por nombre. |
| `health` | URL de salud, no archivo. Sin valor efectivo, `routeHealthCheck` utiliza `/up`. |

Llama a `app.withRouting(...)` sobre la instancia de `Application` importada de `orionis` antes de `app.create()`. Devuelve esa misma instancia de forma síncrona. La fachada del mismo nombre en `orionis.support.facades` devuelve un objeto esperable y no permite reabrir la configuración de arranque. Tanto `docs` como `inertia` se pasan solo por nombre.

Usa la opción `inertia` para registrar las rutas de páginas. `serve` puede preparar el cliente antes de iniciar los workers HTTP. Los valores de `docs` y `health` indican las URL de los endpoints.

Las listas conservan el orden. `None` produce una lista vacía; no se admiten tuplas. Cada llamada sustituye **todos** los contextos: llamadas parciales sucesivas no acumulan opciones.

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Preserve the application's configured route files."""

app.withRouting(
    api="routes/api.py",
    web="routes/web.py",
    console="routes/console.py",
    ai="routes/ai.py",
    websocket="routes/websocket.py",
    health="/up",
)
```

Crea `routes/admin.py` antes de utilizarlo. Los archivos se resuelven respecto a `basePath`, deben existir y cumplir la validación de imports de `orionis.support.facades`, o ser un archivo vacío admitido. Un tipo incompatible produce `TypeError`; un archivo ausente, `FileNotFoundError`. Las órdenes de reparación bootstrap pueden permitir temporalmente el archivo ausente del contexto reparado.

La sintaxis de los registros se documenta en [Rutas HTTP](/es/http/routing), [consola](/es/console/command-routing), [MCP](/es/mcp) y [Realtime](/es/realtime).

<a id="bootstrap-providers"></a>
## withProviders(): servicios

```text
withProviders(*providers: type[IServiceProvider]) -> Self
```

Recibe clases compatibles, no instancias. La aplicación carga además proveedores nativos y descubre clases concretas en `app_providers`. Eager y deferred tienen distintos tiempos de construcción y boot; consulta [Proveedores](/es/application/container/providers) para creación, orden y DI.

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Register the existing application service provider."""

from app.providers.app_service_provider import AppServiceProvider

app.withProviders(AppServiceProvider)
```

<a id="bootstrap-middleware"></a>
## withMiddleware(): middleware global HTTP

```text
withMiddleware(*middleware: type[IBaseMiddleware]) -> Self
getMiddleware() -> list[type[IBaseMiddleware]]
```

Añade clases conservando el orden y evitando duplicados por módulo/clase. Rechaza instancias y clases ajenas al contrato con `TypeError`. No inicia la cadena ni configura middleware de comandos CLI.

```python
# ruff: noqa: ARG002, F821
# Preserve the required middleware hook signature.
# Use the app already defined in the existing bootstrap/app.py.
"""Declare and register application middleware."""

from orionis.http import BaseMiddleware, NextCallable, Request, Response


class ApplicationDocsMiddleware(BaseMiddleware):
    """Continue the request through the configured HTTP stack."""

    async def handle(self, request: Request, call_next: NextCallable) -> Response:
        """Return the next response without changing its content.

        Parameters
        ----------
        request : Request
            Current HTTP request supplied by the kernel.
        call_next : NextCallable
            Callable that continues middleware and route dispatch.

        Returns
        -------
        Response
            Response produced by the next middleware or route.
        """
        return await call_next()


app.withMiddleware(ApplicationDocsMiddleware)
```

[Middlewares](/es/http/middleware) explica cómo el kernel combina este registro con su capa nativa y los middleware de rutas.

```python
def middleware_names(app):
    return [item.__name__ for item in app.getMiddleware()]
```

<a id="bootstrap-exceptions"></a>
## withExceptionHandler(): manejador global

```text
withExceptionHandler(handler: type[IBaseExceptionHandler]) -> Self
```

Sustituye el descriptor por la clase elegida; tipos o clases incompatibles producen `TypeError`.

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Select the existing application exception handler."""

from app.exceptions.handler import ExceptionHandler

app.withExceptionHandler(ExceptionHandler)
```

`await app.getExceptionHandler()` lo construye mediante DI después de crear la aplicación. Consulta [Manejo de excepciones](/es/exceptions) para personalizarlo.

```python
async def selected_handler(app):
    handler = await app.getExceptionHandler()
    return type(handler).__name__
```

<a id="bootstrap-scheduler"></a>
## withScheduler(): clase de agenda

```text
withScheduler(scheduler: type[IBaseScheduler]) -> Self
```

Sustituye la clase de agenda. Requiere una subclase de `IBaseScheduler`; en otro caso produce `TypeError`.

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Select the existing application scheduler."""

from app.console.scheduler import Scheduler

app.withScheduler(Scheduler)
```

`await app.getScheduler()` construye su instancia. Registrarla o crear la aplicación no inicia un reloj: [Schedule y tareas](/es/console/task-scheduling) explica `tasks()`, `Schedule.command()` y `schedule:work`.

```python
async def preview_agenda(app, schedule):
    scheduler = await app.getScheduler()
    await scheduler.tasks(schedule)
    return await schedule.info()
```

```python
def schedule_reports(schedule):
    return schedule.command("list").dailyAt("08:00")
```

<a id="bootstrap-config-setters"></a>
## withConfig...(): valores por sección

Todos los setters son síncronos, aceptan campos opcionales por nombre y devuelven `Self`. `options` representa `orionis.foundation.config.options`; sus TypedDict describen los tipos nativos. Los campos omitidos usan los valores predeterminados de la entidad al crear en frío, después de mezclar los archivos de configuración.

| Firma | Sección |
| --- | --- |
| `withConfigApp(**app_config: Unpack[options.AppOptions]) -> Self` | `app` |
| `withConfigAuth(**auth_config: Unpack[options.AuthOptions]) -> Self` | `auth` |
| `withConfigMcp(**mcp_config: Unpack[options.McpOptions]) -> Self` | `mcp` |
| `withConfigCache(**cache_config: Unpack[options.CacheOptions]) -> Self` | `cache` |
| `withConfigHttp(**http_config: Unpack[options.HttpOptions]) -> Self` | `http` |
| `withConfigInertia(**inertia_config: Unpack[options.InertiaOptions]) -> Self` | [`inertia`](/es/inertia/configuration) |
| `withConfigOpenAPI(**openapi_config: Unpack[options.OpenAPIOptions]) -> Self` | [`openapi`](/es/openapi/configuration) |
| `withConfigHttpClient(**http_client_config: Unpack[options.HttpClientOptions]) -> Self` | `http_client` |
| `withConfigDatabase(**database_config: Unpack[options.DatabaseOptions]) -> Self` | `database` |
| `withConfigFilesystems(**filesystems_config: Unpack[options.FilesystemsOptions]) -> Self` | `filesystems` |
| `withConfigLogging(**logging_config: Unpack[options.LoggingOptions]) -> Self` | `logging` |
| `withConfigMail(**mail_config: Unpack[options.MailOptions]) -> Self` | `mail` |
| `withConfigQueue(**queue_config: Unpack[options.QueueOptions]) -> Self` | `queue` |
| `withConfigSession(**session_config: Unpack[options.SessionOptions]) -> Self` | `session` |
| `withConfigTesting(**testing_config: Unpack[options.TestingOptions]) -> Self` | `testing` |
| `withConfigVite(**vite_config: Unpack[options.ViteOptions]) -> Self` | [`vite`](/es/views/vite) |

Repetir un setter reemplaza su diccionario pendiente de sección. Después, los archivos de configuración sobrescriben los campos coincidentes del primer nivel; un valor anidado del archivo reemplaza el valor pendiente coincidente. Durante `create()` en frío se construyen y validan las secciones nativas efectivas mediante sus entidades. El setter solo registra opciones. Consulta descubrimiento, defaults y errores en [Configuración tipada](/es/application/configuration).

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Record pending application options before creation."""

# Keep this with the existing bootstrap settings, before app.create().
app.withConfigApp(name="Application settings demo", debug=False)
```

Un `config/app.py` descubierto puede reemplazar ambos campos; edita la fuente que controla la opción. `hashing`, `realtime`, `scheduler` y `view` no tienen setter dedicado: utiliza sus archivos de configuración. Tras restaurar una compilación válida, todos los setters conservan la instantánea, incluso después de crear la aplicación. Sin instantánea restaurada, un setter posterior a la creación produce `RuntimeError`. Los cambios en ejecución usan `app.config(...)` y no reescriben el artefacto compilado.

Adapta las declaraciones de `bootstrap/app.py` antes de su paso final de creación. Conserva las rutas y opciones que ya usa el proyecto.

```python
def apply_sections(app, sections):
    if "app" in sections:
        app.withConfigApp(**sections["app"])
    if "auth" in sections:
        app.withConfigAuth(**sections["auth"])
    if "mcp" in sections:
        app.withConfigMcp(**sections["mcp"])
    if "cache" in sections:
        app.withConfigCache(**sections["cache"])
    if "http" in sections:
        app.withConfigHttp(**sections["http"])
    if "inertia" in sections:
        app.withConfigInertia(**sections["inertia"])
    if "openapi" in sections:
        app.withConfigOpenAPI(**sections["openapi"])
    if "http_client" in sections:
        app.withConfigHttpClient(**sections["http_client"])
    if "database" in sections:
        app.withConfigDatabase(**sections["database"])
    if "filesystems" in sections:
        app.withConfigFilesystems(**sections["filesystems"])
    if "logging" in sections:
        app.withConfigLogging(**sections["logging"])
    if "mail" in sections:
        app.withConfigMail(**sections["mail"])
    if "queue" in sections:
        app.withConfigQueue(**sections["queue"])
    if "session" in sections:
        app.withConfigSession(**sections["session"])
    if "testing" in sections:
        app.withConfigTesting(**sections["testing"])
    if "vite" in sections:
        app.withConfigVite(**sections["vite"])
    return app


def configure_application(app):
    return apply_sections(app, {"app": {"name": "Report center"}})
```

<a id="bootstrap-paths"></a>
## withConfigPaths(): directorios

```text
withConfigPaths(**paths: Unpack[options.PathsOptions]) -> Self
```

Usa claves reales como `app_http_controllers` o `resources_views`. Un string relativo se resuelve respecto a `basePath`; un `Path` relativo, respecto al directorio de trabajo. `None` o una clave conocida omitida utiliza el predeterminado; otro tipo en una clave conocida produce `TypeError` y conserva el mapa anterior. Las claves desconocidas se ignoran. `root` siempre procede de `basePath`.

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
"""Override selected application directory paths."""

app.withConfigPaths(
    resources_views="resources/templates",
    app_http_controllers="app/http/handlers",
)
```

Reconstruye el registro entero: otra llamada parcial puede devolver otros paths a sus defaults. Cambiar `app` no relocaliza las demás claves, definidas independientemente. No crea carpetas. [Directory](/es/application/paths-and-caching) enumera el registro completo.

<a id="bootstrap-create"></a>
## create(), boot() y ejecución

Conserva el `app.create()` final existente. Confirma la configuración y registra proveedores eager; ejecuta sus hooks síncronos y deja los asíncronos para el runtime propietario. La creación es idempotente. `isCreated` y el alias histórico `isBooted` describen creación; `areProvidersBooted` exige además terminar los hooks eager pendientes. `isHttpReady` también exige ambos handlers HTTP.

Ejecuta comandos y pruebas conscientes de la aplicación mediante el CLI nativo del proyecto. Deja el arranque y cierre al servidor o al CLI. Consulta la propiedad del runtime en [Entradas de ejecución](/es/application/server-entrypoints) y [Ciclo de vida](/es/application/lifecycle). El servidor selecciona ASGI/RSGI; no existe un método de bootstrap `withKernel()`.

Utiliza este flujo solo en un proceso aislado que controle el arranque y el cierre. Los entornos HTTP y de consola ya gestionan esos pasos.

```python
def finish_bootstrap(app):
    return app.create()


async def read_from_host(app):
    await app.boot()
    try:
        return app.config("app.name")
    finally:
        await app.aclose()
```
