---
title: "Directorios y caché de arranque"
description: "Registro completo de Directory, rutas del proyecto y alcance de la caché en disco por worker, servidor y tarea de Fargate."
editUrl: true
lastUpdated: false
---

La aplicación resuelve directorios y puede persistir metadatos de arranque en archivos. Ambos pertenecen a una instalación concreta: no convierten servicios, scopes ni datos del proceso en estado distribuido.

<a id="directory-construction"></a>
## Acceder a los directorios

```text
Directory(app: IApplication) -> None
```

`Directory`, de `orionis.foundation.directory`, implementa `IDirectory` y copia el mapa de rutas de una aplicación configurada. Inyecta la clase concreta `Directory` como abajo, o construye `Directory(app)` cuando ya tienes una `IApplication` configurada. No se garantiza un binding automático de `IDirectory`. Antes de confirmar configuración mediante creación o restauración compilada, `app.path()` produce `RuntimeError`.

Sus métodos síncronos devuelven `Path` sin crear carpetas ni leer archivos. Guarda este comando completo en el directorio de comandos configurado, normalmente `app/console/commands/application_paths_command.py`:

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Compare configured directories through a native application command."""

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from orionis.foundation.directory import Directory


class ApplicationPathsCommand(BaseCommand):
    """Check named directories and independent routing copies."""

    signature: str = "docs:application-paths"
    description: str = "Check the current application's configured directories."
    timestamps: bool = False

    async def handle(self, app: IApplication, directory: Directory) -> int:
        """Resolve paths without creating or deleting application files.

        Parameters
        ----------
        app : IApplication
            Existing application injected by Reactor.
        directory : Directory
            Concrete directory service constructed from that application's map.

        Returns
        -------
        int
            Zero after checking paths and routing-copy isolation.
        """
        assert directory.root() == app.basePath == app.path("root")
        assert directory.storageAppPrivate() == app.path("storage_app_private")
        expected = app.routingPaths()
        routes = app.routingPaths()
        routes.clear()
        assert app.routingPaths() == expected
        assert app.path("missing_docs_path") is None
        self.writeLine(f"private_storage={directory.storageAppPrivate()}")
        self.writeLine("paths: configured root and independent route copy verified")
        return 0
```

Guarda `tests/application_docs/test_application_paths.py`:

```python
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
# Keep the framework's native TestCase exception assertions.
"""Verify directory snapshots through the native application test runner."""

from orionis.foundation.contracts.application import IApplication
from orionis.foundation.directory import Directory
from orionis.test import TestCase


class TestApplicationPaths(TestCase):
    """Check the configured paths without assuming the working directory."""

    async def testDirectoryMap(self, app: IApplication, directory: Directory) -> None:
        """Compare accessors with the existing read-only path registry.

        Parameters
        ----------
        app : IApplication
            Existing application injected into the selected test method.
        directory : Directory
            Concrete directory service populated from the application.

        Returns
        -------
        None
            Complete the documented assertions.
        """
        self.assertEqual(directory.root(), app.basePath)
        self.assertEqual(directory.config(), app.path("config"))
        self.assertEqual(directory.storageAppPrivate(), app.path("storage_app_private"))
        self.assertIsNone(app.path("missing_docs_path"))
        with self.assertRaises(TypeError):
            app.path()["root"] = directory.storageAppPrivate()

    async def testRoutingCopies(self, app: IApplication) -> None:
        """Keep bootstrap route files unchanged when a returned copy is edited.

        Parameters
        ----------
        app : IApplication
            Existing application retaining its registered routing contexts.

        Returns
        -------
        None
            Complete the documented assertions.
        """
        expected = app.routingPaths()
        copy = app.routingPaths()
        copy.clear()
        self.assertEqual(app.routingPaths(), expected)
        for context in ("api", "web", "console", "ai", "websocket"):
            paths = app.routingPaths(context)
            if paths is not None:
                paths.clear()
                self.assertEqual(app.routingPaths(context), expected[context])
        self.assertIsNone(app.routingPaths("health"))
```

Ejecuta desde la raíz de la aplicación existente:

```shell
uv run --no-sync orionis docs:application-paths
uv run --no-sync orionis tests --start-dir tests/application_docs/test_application_paths.py --no-panel
```

El comando imprime la ruta configurada del almacenamiento privado y confirma las comprobaciones; ambas pruebas pasan. Utiliza el mapa configurado y respeta las rutas sobrescritas por el bootstrap existente. No requiere registrar rutas ni construir una aplicación. Usa [Storage](/es/storage) para operaciones con archivos de negocio.

En un servicio existente, pasa la aplicación inyectada y calcula una ruta sin crear archivos.

```python
from orionis.foundation.directory import Directory


def report_directory(app):
    directory = Directory(app)
    return directory.storageApp() / "reports"
```

<a id="directory-methods"></a>
## Referencia completa de Directory

Todos los métodos siguientes tienen firma `nombre() -> Path`, sin argumentos adicionales. Son accesos al mapa capturado; una clave ausente en un mapa incompleto produce `KeyError`. Los defaults se resuelven respecto a `basePath`.

| Método | Clave de app.path | Ruta predeterminada |
|---|---|---|
| `root()` | `root` | `.` |
| `app()` | `app` | `app` |
| `appConsole()` | `app_console` | `app/console` |
| `appConsoleCommands()` | `app_console_commands` | `app/console/commands` |
| `appConsoleListeners()` | `app_console_listeners` | `app/console/listeners` |
| `appExceptions()` | `app_exceptions` | `app/exceptions` |
| `appHttp()` | `app_http` | `app/http` |
| `appHttpControllers()` | `app_http_controllers` | `app/http/controllers` |
| `appHttpMiddleware()` | `app_http_middleware` | `app/http/middleware` |
| `appHttpSchemas()` | `app_http_schemas` | `app/http/schemas` |
| `appHttpSchemasRules()` | `app_http_schemas_rules` | `app/http/schemas/rules` |
| `appModels()` | `app_models` | `app/models` |
| `appMcp()` | `app_mcp` | `app/mcp` |
| `appMcpServers()` | `app_mcp_servers` | `app/mcp/servers` |
| `appMcpTools()` | `app_mcp_tools` | `app/mcp/tools` |
| `appMcpResources()` | `app_mcp_resources` | `app/mcp/resources` |
| `appMcpPrompts()` | `app_mcp_prompts` | `app/mcp/prompts` |
| `appRealtime()` | `app_realtime` | `app/realtime` |
| `appRealtimeSockets()` | `app_realtime_sockets` | `app/realtime/sockets` |
| `appRealtimeHubs()` | `app_realtime_hubs` | `app/realtime/hubs` |
| `appProviders()` | `app_providers` | `app/providers` |
| `appNotifications()` | `app_notifications` | `app/notifications` |
| `appServices()` | `app_services` | `app/services` |
| `appFacades()` | `app_facades` | `app/facades` |
| `appJobs()` | `app_jobs` | `app/jobs` |
| `appContracts()` | `app_contracts` | `app/contracts` |
| `bootstrap()` | `bootstrap` | `bootstrap` |
| `config()` | `config` | `config` |
| `database()` | `database` | `database` |
| `databaseFactories()` | `database_factories` | `database/factories` |
| `databaseMigrations()` | `database_migrations` | `database/migrations` |
| `databaseSchemas()` | `database_schemas` | `database/schemas` |
| `databaseSeeders()` | `database_seeders` | `database/seeders` |
| `resources()` | `resources` | `resources` |
| `resourcesCss()` | `resources_css` | `resources/css` |
| `resourcesJs()` | `resources_js` | `resources/js` |
| `resourcesLang()` | `resources_lang` | `resources/lang` |
| `resourcesViews()` | `resources_views` | `resources/views` |
| `routes()` | `routes` | `routes` |
| `storage()` | `storage` | `storage` |
| `storageApp()` | `storage_app` | `storage/app` |
| `storageAppPrivate()` | `storage_app_private` | `storage/app/private` |
| `storageAppPublic()` | `storage_app_public` | `storage/app/public` |
| `storageFramework()` | `storage_framework` | `storage/framework` |
| `storageLogs()` | `storage_logs` | `storage/logs` |
| `tests()` | `tests` | `tests` |

`root()` siempre es `basePath`. Los métodos equivalentes de `IDirectory` expresan el mismo contrato. `app.path()` expone el registro de solo lectura completo; `app.path("clave")` devuelve la ruta o `None` si no existe.

Configura cambios con `withConfigPaths()` antes de crear la aplicación, utilizando las claves de la tabla. Una cadena relativa usa la raíz del proyecto; un `Path` relativo usa el directorio de trabajo. Cada clave tiene su default independiente: cambiar `app` no relocaliza automáticamente `app_models`. Otros tipos en claves conocidas producen `TypeError` y conservan el mapa anterior; las claves desconocidas se ignoran. Cada llamada válida reconstruye el registro entero; consulta [Opciones de bootstrap](/es/application/bootstrap#bootstrap-paths).

Comprueba qué directorios configurados faltan sin crearlos.

```python
from orionis.foundation.directory import Directory


def missing_directories(app):
    paths = Directory(app)
    candidates = (
        paths.root(),
        paths.app(),
        paths.appConsole(),
        paths.appConsoleCommands(),
        paths.appConsoleListeners(),
        paths.appExceptions(),
        paths.appHttp(),
        paths.appHttpControllers(),
        paths.appHttpMiddleware(),
        paths.appHttpSchemas(),
        paths.appHttpSchemasRules(),
        paths.appModels(),
        paths.appMcp(),
        paths.appMcpServers(),
        paths.appMcpTools(),
        paths.appMcpResources(),
        paths.appMcpPrompts(),
        paths.appRealtime(),
        paths.appRealtimeSockets(),
        paths.appRealtimeHubs(),
        paths.appProviders(),
        paths.appNotifications(),
        paths.appServices(),
        paths.appFacades(),
        paths.appJobs(),
        paths.appContracts(),
        paths.bootstrap(),
        paths.config(),
        paths.database(),
        paths.databaseFactories(),
        paths.databaseMigrations(),
        paths.databaseSchemas(),
        paths.databaseSeeders(),
        paths.resources(),
        paths.resourcesCss(),
        paths.resourcesJs(),
        paths.resourcesLang(),
        paths.resourcesViews(),
        paths.routes(),
        paths.storage(),
        paths.storageApp(),
        paths.storageAppPrivate(),
        paths.storageAppPublic(),
        paths.storageFramework(),
        paths.storageLogs(),
        paths.tests(),
    )
    return [path for path in candidates if not path.is_dir()]
```

<a id="bootstrap-disk-cache"></a>
## Qué guarda la caché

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

`compile(path=None, invalidation_paths=None) -> None` activa la persistencia. Sin un path explícito utiliza `storage/framework/cache`. El bootstrap generado selecciona `storage/framework/bootstrap` y vigila también otros directorios del proyecto. Los archivos se crean cuando cada componente necesita persistir su información:

| Archivo JSON sin extensión | Alcance |
|---|---|
| `config` | Configuración resuelta y metadatos de directorios, proveedores, rutas, middleware, kernels, scheduler y handler. |
| `commands` | Registro y argumentos de comandos de Reactor. |
| `routes` | Descriptores compilados de rutas HTTP, WebSocket y Hub. |

No guarda objetos de servicios vivos, conexiones abiertas, event loops, locks de asyncio, usuarios autenticados ni instancias scoped. Tampoco es la caché de negocio administrada por la fachada Cache.

La instantánea `config` puede contener claves y credenciales. Conserva su directorio privado, confiable y fuera del control de versiones; decodificar referencias tipadas puede importar módulos. El archivo contiene metadatos de formato, generación y hash de fuentes junto a los datos serializados. La escritura usa un temporal hermano y reemplaza el destino. Ese reemplazo evita un archivo parcialmente escrito, pero no es un lock distribuido que coordine todos los procesos que regeneran contenido. [Entorno: persistencia JSON](/es/environment/compiled-configuration) detalla tipos, credenciales, invalidación, archivos corruptos y por qué no hay `env.json`.

`app.compiled` indica que la persistencia está habilitada, incluso ante un miss; `app.compiledPath` identifica el directorio real. Un acierto de `config` en `compile()` restaura y congela el bootstrap antes de los registros posteriores. Los `with...` reutilizan esa instantánea. Los callbacks de lifespan se registran por proceso y no se guardan en esos archivos; los proveedores vuelven a registrar sus servicios en cada contenedor. La creación en frío valida la configuración nativa efectiva; una instantánea válida omite el descubrimiento de dataclasses y esa validación nativa. No se persisten los cambios activos de `config()`. Congelar convierte listas y tuplas en tuplas; descongelar la copia de ejecución convierte ambas en listas, independientemente de que el serializador pueda conservar tuplas.

<a id="cache-deployment-scope"></a>
## Worker, servidor y tarea de Fargate

| Nivel | Memoria de aplicación | Archivos compilados |
|---|---|---|
| Solicitud o comando | Tiene su scope; comparte la aplicación de su proceso. | No se crea una caché por petición o comando. |
| Varios workers del mismo servidor | Cada proceso conserva su Application, bindings, singleton y locks. | Pueden reutilizar archivos si resuelven el mismo directorio del mismo filesystem. |
| Servidores o contenedores con discos separados | No comparten memoria. | Generan cachés independientes aunque la cadena de path sea idéntica. |
| Varias tareas Fargate con almacenamiento local | Cada proceso y tarea conserva su propio estado. | Una tarea no utiliza automáticamente los archivos locales de otra. |
| Volumen montado explícitamente en común | No convierte los contenedores en una sola aplicación. | Solo comparten archivos que realmente estén dentro del volumen montado. |

En Fargate, el almacenamiento efímero pertenece a la tarea; los contenedores Linux de una misma tarea pueden compartirlo si así se configuran sus volúmenes y montajes. No equivale a un disco global del servicio. Consulta [almacenamiento efímero de tareas](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-task-storage.html).

Un almacenamiento persistente y compartido como EFS requiere configuración explícita en el despliegue. Esa capacidad de infraestructura no hace que Orionis coordine automáticamente su caché entre tareas. La diferencia entre almacenamiento efímero y persistente se describe en [opciones de almacenamiento de ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/using_data_volumes.html).

La consecuencia para Orionis se deriva de su uso de rutas locales: planifica la regeneración al reemplazar una tarea y no uses la existencia de un archivo de otra instalación como garantía. El snapshot contiene paths absolutos y referencias de componentes; mezclar releases o configuraciones diferentes en el mismo directorio puede restaurar datos incorrectos. La huella vigila archivos, no un identificador de servidor ni una task de AWS.

```mermaid
flowchart TD
    accTitle: Memoria de workers y caché de disco
    A[Instalación o tarea A] --> B[Worker A1: Application y singleton propios]
    A --> C[Worker A2: Application y singleton propios]
    B --> D[Directorio compilado A]
    C --> D
    E[Otra tarea con disco separado] --> F[Worker B: memoria propia]
    F --> G[Directorio compilado B]
```

<a id="cache-refresh"></a>
## Cambios, invalidación y limpieza

El hash utiliza rutas absolutas ordenadas y deduplicadas, mtime en nanosegundos y tamaño. Cada instancia de caché lo memoiza durante 0.5 segundos; cambios que conserven tamaño y mtime pueden pasar inadvertidos. El bootstrap siempre vigila `core_paths.py`, `core_config.py` y `core_providers.py`, comprueba la versión de caché y exige las secciones y proveedores nativos. Los directorios aportan `*.py`; `.env` debe declararse como archivo y existir cuando se llama a `compile()`. Cambios exclusivos en variables del sistema no alteran esa huella. No se reconstruye la configuración de procesos ya iniciados.

<a id="compiled-pages"></a>

**Rutas de página y estado compilado.** En frío, registra `withRouting(inertia=...)` y las opciones de `withConfigInertia(...)` antes de `create()`. Cuando otro proceso restaura la instantánea, `create()` compara estas declaraciones con las rutas y opciones de página guardadas. Si coinciden, reutiliza la instantánea. Si cambian, reconstruye la configuración efectiva y persiste el nuevo estado. Al retirar la declaración de páginas también elimina las rutas guardadas. Esta comprobación no vigila cambios dentro de un worker en marcha.

Para comprobar la transición, arranca una vez con páginas y otra con la misma configuración. Luego retira solo el argumento `inertia`, reinicia y revisa `uv run orionis route:list`. Las rutas de página anteriores deben desaparecer. Conserva los archivos ordinarios del bootstrap en `invalidation_paths`.

Un artefacto ausente o con estructura decodificada inválida produce un miss; JSON malformado, tags desconocidos o tipos importados no disponibles pueden producir errores de decodificación/importación. Elimina un artefacto inutilizable del directorio compilado real antes de iniciar otro proceso. Usa únicamente archivos confiables del despliegue.

Para limpiar metadatos compilados mediante el comando nativo de limpieza amplia en la instalación afectada, puedes ejecutar:

```shell
uv run --no-sync orionis optimize:clear
uv run --no-sync python -B reactor optimize:clear
```

Son alternativas. El comando elimina los artefactos compilados y también bytecode y directorios de construcción del proyecto: consulta [su alcance completo](/es/console/built-in-application#command-optimize-clear). Un CLI con otro filesystem no borra el disco de una tarea remota. Reinicia los workers que deben cargar los cambios; borrar un archivo no elimina servicios singleton ya construidos ni vuelve a ejecutar la configuración de una aplicación existente.

`optimize` valida fuentes Python en memoria; no es un precalentamiento de toda la caché. Para entender la primera creación y los arranques con snapshot válido consulta [Ciclo de vida](/es/application/lifecycle).

`orionis bootstrap:config [file]` restaura configuración ausente desde las plantillas de la release. Una recuperación exitosa invalida los artefactos compilados; su contexto omite la lectura y escritura de la instantánea del bootstrap. El nombre opcional omite `.py`. Consulta [comandos de bootstrap](/es/console/built-in-application).

Adapta las declaraciones de `bootstrap/app.py` antes de su paso final de creación. Conserva las rutas y opciones que ya usa el proyecto.

```python
def configure_pages(app, inertia_options):
    app.withConfigPaths(resources_views="resources/views")
    app.withRouting(inertia="routes/pages.py")
    app.withConfigInertia(**inertia_options)
    return app.create()
```
