---
title: "Arquitectura y ciclo de vida de la aplicación"
description: "Comprende ASGI/RSGI, el recorrido HTTP, el arranque y cierre de la aplicación y la responsabilidad de cada directorio de un proyecto Orionis."
editUrl: true
lastUpdated: false
---

Esta guía describe Orionis, desde el bootstrap de la aplicación hasta su ejecución HTTP y CLI. El árbol del proyecto y el ejemplo de bootstrap utilizan el esqueleto **SSR** actual. Cada stack registra sus rutas y servicios. Ejecuta los comandos de aplicación desde su raíz con `uv run orionis ...`.

## Arquitectura general y ASGI/RSGI

`Application` extiende el `Container` de inyección de dependencias y coordina la configuración y los puntos de entrada de la aplicación. Es un singleton por clase concreta dentro del proceso, de modo que instanciar de nuevo esa clase reutiliza la primera raíz de aplicación. Expone ASGI mediante `__call__(scope, receive, send)` y RSGI mediante `__rsgi__(scope, protocol)`. Sus adaptadores normalizan los metadatos y el acceso al cuerpo, y delegan en el mismo kernel HTTP. Los controladores utilizan `Request`, dependencias y respuestas de Orionis sin escribir implementaciones diferentes para cada servidor.

`uv run orionis serve` inicia Granian con RSGI por defecto. `uv run orionis serve --interface asgi` selecciona la misma aplicación mediante ASGI. En ambos casos, el objeto de aplicación se exporta como `app` desde `bootstrap/app.py`. Consulta [Primer arranque](/es/getting-started/quick-start) para conocer las opciones del servidor.

Los eventos de startup y shutdown preparan y cierran el contexto de ejecución de la aplicación; no se ejecutan por cada petición. En el arranque HTTP habitual se inicializa el kernel y se preparan rutas, planes de invocación y middleware antes de anunciar que la aplicación está lista.

## Ciclo de vida de una petición HTTP

El recorrido de una petición admitida sigue este orden:

1. **Entrada y adaptación.** El servidor llama al punto de entrada ASGI o RSGI. Orionis selecciona el manejador HTTP y construye el adaptador que expone método, ruta, encabezados y datos de conexión.
2. **Comprobaciones previas a la admisión.** Una política especial de endpoint, cuando existe, puede responder inmediatamente. Después, el kernel intenta reservar capacidad de ejecución; si está agotada, responde `503` con `Retry-After: 1`, sin abrir un scope de petición.
3. **Contexto de petición.** El kernel abre un scope del contenedor mediante `ContextVar` y lo identifica como contexto HTTP. Los servicios `scoped` resueltos durante ese trabajo pertenecen a ese scope. En este momento todavía no existe el objeto `Request` de la ruta.
4. **Guardas internas.** Se procesan proxies de confianza, mantenimiento, seguridad y CORS; después se comprueban los encabezados de longitud del cuerpo y el límite de frecuencia, cuando está habilitado. Estas comprobaciones pueden producir respuestas anticipadas sin ejecutar controladores.
5. **Resolución de ruta.** El resolver busca el método y la ruta compilada y convierte sus parámetros. `HEAD` utiliza la ruta `GET`; `OPTIONS` puede responder con los métodos admitidos. Tras una coincidencia HTTP se crea `Request`, con sus parámetros y límites, y se registra en el scope. El cuerpo se lee cuando se solicita.
6. **Contexto web o API.** Una ruta web ordinaria ejecuta sesión, CSRF e identidad de sesión, en ese orden. Una ruta API utiliza el guard bearer seleccionado por `auth.api_guard` o por la propia ruta, ya sea tokens personales (`token`) o el guard opcional `jwt`. La resolución de identidad acepta credenciales ausentes para rutas de invitados. Exige autenticación o permisos mediante el middleware correspondiente. `public()` omite estas capas de contexto.
7. **Middleware de aplicación y ruta.** A continuación se ejecutan los registrados con `withMiddleware()` y luego los propios de la ruta, respetando las exclusiones configuradas. `public()` conserva estos middleware. Cada capa recibe `Request` y una continuación `call_next()` utilizable una sola vez; puede devolver una respuesta sin continuar.
8. **Invocación con dependencias.** El contenedor invoca la función o construye el controlador e invoca su acción, resolviendo dependencias y parámetros. El manejador devuelve `Response`; un `dict` o `msgspec.Struct` se convierte en respuesta JSON. Las rutas de vista renderizan su plantilla.
9. **Retorno y envío.** El resultado vuelve por las capas de middleware y se guarda la sesión cuando corresponde. El kernel aplica el procesamiento final de CORS y el adaptador entrega estado, encabezados y contenido mediante el protocolo seleccionado. Las tareas adjuntas a la respuesta se esperan después del envío satisfactorio, mientras el scope sigue activo.
10. **Finalización.** En `finally`, el kernel cierra los archivos multipart retenidos por `Request`, sale del scope y libera la capacidad reservada. El scope elimina referencias y restaura el contexto anterior: no llama automáticamente a `close()` o `aclose()` de servicios arbitrarios ni espera tareas creadas libremente. Cada propietario debe cerrar sus recursos y esperar su trabajo antes de abandonar el scope.

Las excepciones del procesamiento se traducen en respuestas mediante las reglas del kernel, un fallback o el manejador configurado con `withExceptionHandler()`. La validación web ordinaria se convierte dentro de la sesión para conservar errores; la API recibe errores estructurados. Los fallos durante el envío o las tareas posteriores se propagan fuera de esa traducción: una respuesta ya iniciada no puede sustituirse por otra. La cancelación también activa la limpieza.

El diagrama representa el recorrido HTTP normal admitido. Las respuestas anticipadas y los errores pueden omitir etapas posteriores.

```mermaid
flowchart TD
    accTitle: Recorrido normal de una petición HTTP en Orionis
    accDescr: El servidor entrega la petición al adaptador. Tras la admisión se abre el scope, se ejecutan guardas, se resuelve la ruta y se aplican contexto y middleware. El contenedor invoca el manejador; después se envía la respuesta y se limpian los recursos de petición.
    A["Servidor ASGI o RSGI"] --> B["Adaptador y admisión"]
    B --> C["Abrir scope HTTP"]
    C --> D["Guardas internas"]
    D --> E["Resolver ruta y registrar Request"]
    E --> F["Contexto web o API"]
    F --> G["Middleware de aplicación y ruta"]
    G --> H["Dependencias y manejador"]
    H --> I["Retorno, respuesta y tareas adjuntas"]
    I --> J["Cerrar uploads, scope y reserva"]
```

Amplía estos contratos en [Controladores HTTP](/es/http/controllers), [Middleware y seguridad](/es/http/middleware) y [Scopes y concurrencia](/es/application/container/scopes-and-concurrency). Los flujos específicos se explican en [WebSockets](/es/realtime/websocket), [Streaming y SSE](/es/realtime/streaming-and-sse) y [MCP](/es/mcp).

```python
from orionis.support.facades import Route


def publish_status(controller):
    return Route.get("/status", controller).public()
```

## Estructura del proyecto

Este árbol abreviado corresponde al **stack SSR**, la variante que incluye el `bootstrap/app.py` explicado en esta sección. Blank es el stack predeterminado del instalador y ofrece una base menor con directorios de extensión, archivos de rutas y un `Scheduler` registrado con la agenda vacía. Tú añades los controladores de negocio y las migraciones. Consulta [Instalación y stacks](/es/getting-started/installation) para elegir tu punto de partida.

```text
proyecto/
├── app/
│   ├── console/
│   │   └── scheduler.py
│   ├── exceptions/handler.py
│   ├── http/
│   │   ├── controllers/
│   │   ├── middleware/global_middleware.py
│   │   └── schemas/
│   ├── models/user.py
│   └── providers/app_service_provider.py
├── bootstrap/
│   ├── app.py
│   └── lifespan.py
├── config/
│   ├── openapi.py
│   ├── vite.py
│   └── …
├── database/
│   ├── factories/
│   ├── migrations/
│   ├── schemas/
│   └── seeders/
├── resources/
│   ├── lang/
│   └── views/
├── routes/
│   ├── api.py
│   ├── console.py
│   └── web.py
├── storage/
│   └── app/public/
├── tests/test_example.py
├── .env
├── .env.reference
├── .python-version
├── pyproject.toml
├── uv.lock
└── reactor
```

El árbol muestra archivos seleccionados después de la instalación. El instalador genera `.env`, prepara `.venv` y resuelve `uv.lock`, conservando `.env.reference` como referencia de opciones. Directorios como `storage/app/private`, `storage/framework` y `storage/logs` aparecen según los servicios utilizados; su contenido es de ejecución. El registro de rutas de Orionis contempla más ubicaciones posibles, pero no significa que cada stack las cree todas.

## Directorio app

`app/` contiene los componentes propios de la aplicación. En SSR se distribuyen así:

| Ubicación | Responsabilidad |
| --- | --- |
| `app/http/controllers/` | Manejadores HTTP de autenticación, dashboard, perfil y páginas administrativas de ejemplo. SSR también registra un archivo de rutas API inicialmente vacío. |
| `app/http/middleware/` | Interceptar solicitudes y delegar al siguiente paso. `GlobalMiddleware` es el punto de extensión incluido. |
| `app/http/schemas/` | Declarar los datos y reglas de validación de formularios de autenticación y perfil. |
| `app/models/` | Representar entidades persistentes; SSR incluye `User`. |
| `app/providers/` | Registrar servicios en el contenedor y realizar la preparación prevista por los providers. |
| `app/console/` | Comandos propios en `commands/` y declaración de tareas en `scheduler.py`. |
| `app/exceptions/` | Personalizar el tratamiento de excepciones mediante `handler.py`. |

La tabla describe ubicaciones, no una ejecución automática de todos sus componentes. Para implementarlos, continúa con [Contenedor de servicios](/es/application/container), [Validación](/es/validation/declaring-schemas), [Comandos](/es/console/commands-and-arguments), [Programación de tareas](/es/console/task-scheduling) y [Excepciones](/es/exceptions).

## Directorio bootstrap y ciclo de vida de la aplicación

`bootstrap/` conecta la configuración y los componentes con `Application`. `app.py` construye y prepara la aplicación; `lifespan.py` reúne las acciones que deben ejecutarse al iniciar o cerrar un contexto.

### Archivo bootstrap/app.py

Este es un fragmento de referencia para leer el bootstrap SSR oficial, no un reemplazo de `bootstrap/app.py` ni otra aplicación que debas construir. Localiza los registros equivalentes de tu bootstrap actual. Cambia solo un registro que la funcionalidad necesite, conservando la instancia, las rutas, los providers y el propietario de su ciclo de vida.

Lee los pasos correspondientes de tu archivo existente:

1. Localiza su instancia de aplicación y la raíz del proyecto que posee.
2. Si utiliza caché de bootstrap, localiza `compile()` antes de los registros.
3. Identifica los callbacks, contextos de rutas, scheduler, handler de excepciones, providers y middleware registrados.
4. Localiza la llamada existente a `app.create()` que prepara esos registros.
5. Deja que el servidor o dispatcher de consola actual gestione el arranque asíncrono, las peticiones o comandos y el cierre.

Estos pasos describen código que ya pertenece a la aplicación. No construyas otra `Application`, llames a `create()` desde un handler de funcionalidad ni reemplaces el archivo por un esqueleto oficial. Los párrafos siguientes explican las llamadas existentes y su orden.

**Application y base_path.** `Application` extiende el contenedor de dependencias y coordina configuración, providers, rutas y entradas HTTP/CLI. `Path(__file__).parent.parent` fija la raíz a partir de la ubicación de `bootstrap/app.py`. Las rutas relativas de la configuración de arranque se resuelven respecto a esa base. Instanciar la clase no habilita por sí solo la caché: esa responsabilidad corresponde a la siguiente llamada.

**compile().** Activa la caché de metadatos de arranque en `storage/framework/bootstrap`; no compila el código Python de la aplicación. Comprueba las rutas de invalidación y recupera una instantánea válida, o permite reconstruirla. En directorios examina recursivamente archivos `*.py`; los archivos indicados expresamente, como `.env`, también participan. Por ello, incluir `resources` no vigila cambios en todas sus plantillas o traducciones.

Se llama antes de registrar componentes porque una instantánea válida restaura la configuración compilada y hace que los métodos `with…` reutilicen esa información. No es un sistema de recarga en vivo: después de cambiar el bootstrap hay que invalidar la instantánea cuando corresponda y reiniciar el proceso. Consulta [Directorios y caché](/es/application/paths-and-caching).

**register_lifespan_callbacks().** Registra funciones para eventos; no las ejecuta al importar este archivo.

`withRouting()` declara y valida los archivos de rutas de los contextos seleccionados. SSR registra web, API y consola, junto con la URL de salud `/up`. Otros stacks también pueden registrar archivos AI y WebSocket. Los cargadores correspondientes procesan los registros al preparar el runtime.

**withScheduler().** Registra la clase `Scheduler` que declara tareas de consola. No empieza a ejecutar tareas durante el bootstrap.

**withExceptionHandler().** Selecciona la clase que reporta y transforma excepciones cuando el runtime la necesita. Registrar el handler no ejecuta sus métodos de tratamiento.

**withProviders().** Incorpora proveedores al registro del contenedor. Durante `create()` se instancian los eager providers y se llama a su `register()`; los `boot()` síncronos se ejecutan entonces y los asíncronos quedan pendientes hasta el arranque asíncrono. Los providers diferidos se resuelven cuando se solicita su servicio. Consulta [Providers](/es/application/container/providers).

**withMiddleware().** Registra las clases globales del pipeline HTTP. Su preparación y ejecución pertenecen al kernel; no procesan una petición durante `create()`. En el recorrido HTTP normal se ejecutan después de resolver la ruta y sus capas de contexto.

**create().** Registra la propia aplicación como `IApplication`, carga y valida configuración, rutas de directorios y metadatos de componentes, prepara providers, establece zona horaria/locale y conserva las políticas del worker. Guarda la caché de configuración cuando debe reconstruirse. Es idempotente: una aplicación ya creada no repite esa preparación.

Los registros `with…` se realizan antes de `create()`. Que `isCreated` sea verdadero no significa que el kernel HTTP esté listo: `create()` no abre un puerto, no ejecuta callbacks STARTUP/SHUTDOWN ni espera los `boot()` asíncronos. El servidor o el despachador de consola conducen esas fases. Para un worker o una integración sin esos runtimes, utiliza `await app.boot()` y libera su ciclo de vida headless con `await app.aclose()` en `finally`. Boot completa el arranque de los eager providers y adquiere la propiedad de los recursos HTTP salientes y de reporte de fallos. Los hooks HTTP y CLI se ejecutan en sus respectivos runtimes. Consulta [Ciclo de vida y recursos](/es/application/lifecycle).

Adapta el arranque existente. Prueba los métodos aparte con un proveedor aislado cuyo método de inicio sea asíncrono.

```python
def finish_registration(app, handler, middleware):
    app.compile(path="storage/framework/bootstrap")
    app.withExceptionHandler(handler)
    app.withMiddleware(middleware)
    return app.create()


async def verify_provider(provider):
    provider.register()
    await provider.boot()
```

### Archivo bootstrap/lifespan.py

Un evento de lifespan representa el inicio o cierre del contexto de ejecución de la aplicación. `Lifespan.STARTUP` y `Lifespan.SHUTDOWN` identifican el momento; `Runtime.CLI` y `Runtime.HTTP` limitan el contexto. Sin `runtime`, el callback es general.

El archivo de registro de SSR proporciona seis callbacks inicialmente vacíos. Conserva disponibles en ejecución los tipos inyectables, como muestra el import de `IApplication`.

```python
from orionis.foundation.contracts.application import IApplication
from orionis.foundation.enums.lifespan import Lifespan
from orionis.foundation.enums.runtimes import Runtime

async def on_startup() -> None:
    """
    Handle application startup.

    Returns
    -------
    None
        Complete the callback without additional startup behavior.
    """

async def on_shutdown() -> None:
    """
    Handle application shutdown.

    Returns
    -------
    None
        Complete the callback without additional shutdown behavior.
    """

async def on_startup_cli() -> None:
    """
    Handle CLI startup.

    Returns
    -------
    None
        Complete the callback without additional CLI startup behavior.
    """

async def on_shutdown_cli() -> None:
    """
    Handle CLI shutdown.

    Returns
    -------
    None
        Complete the callback without additional CLI shutdown behavior.
    """

async def on_startup_http() -> None:
    """
    Handle HTTP startup.

    Returns
    -------
    None
        Complete the callback without additional HTTP startup behavior.
    """

async def on_shutdown_http() -> None:
    """
    Handle HTTP shutdown.

    Returns
    -------
    None
        Complete the callback without additional HTTP shutdown behavior.
    """

def register_lifespan_callbacks(app: IApplication) -> None:
    """
    Register application callbacks through the native lifecycle API.

    Parameters
    ----------
    app : IApplication
        Application receiving the generic and runtime-specific callbacks.

    Returns
    -------
    None
        Attach startup and shutdown callbacks to the application.
    """
    app.on(Lifespan.STARTUP, on_startup)
    app.on(Lifespan.SHUTDOWN, on_shutdown)
    app.on(Lifespan.STARTUP, on_startup_cli, runtime=Runtime.CLI)
    app.on(Lifespan.SHUTDOWN, on_shutdown_cli, runtime=Runtime.CLI)
    app.on(Lifespan.STARTUP, on_startup_http, runtime=Runtime.HTTP)
    app.on(Lifespan.SHUTDOWN, on_shutdown_http, runtime=Runtime.HTTP)
```

| Callback | Evento | Momento de ejecución |
| --- | --- | --- |
| `on_startup` | STARTUP general | Al iniciar un contexto HTTP o una invocación de consola. |
| `on_shutdown` | SHUTDOWN general | Al cerrar normalmente ese contexto. |
| `on_startup_cli` | STARTUP CLI | Antes de ejecutar el comando, una vez preparado su kernel. |
| `on_shutdown_cli` | SHUTDOWN CLI | En la finalización del comando después de un startup satisfactorio. |
| `on_startup_http` | STARTUP HTTP | Durante el arranque solicitado por el servidor, antes de preparar el kernel HTTP. |
| `on_shutdown_http` | SHUTDOWN HTTP | Cuando el servidor solicita el cierre de la aplicación. |

En HTTP se combinan los callbacks generales con los HTTP; en consola, los generales con los CLI. Son conjuntos: un mismo callable repetido se deduplica y no hay orden garantizado entre callbacks, tampoco un orden inverso para shutdown. Si dos acciones dependen entre sí, coordínalas dentro de un mismo callback.

El arranque HTTP normal espera los eager providers asíncronos, ejecuta los callbacks de startup y prepara ambos manejadores HTTP antes de confirmar readiness al servidor. ASGI utiliza mensajes `lifespan`; Granian/RSGI llama a los hooks de inicialización y cierre de Orionis. Con un servidor ASGI, habilita su soporte de lifespan para ejecutar esos eventos.

```mermaid
flowchart TD
    accTitle: Preparación y ciclos de ejecución de Orionis
    accDescr: Crear la aplicación prepara configuración y providers. El runtime HTTP ejecuta startup, prepara el kernel, atiende muchas peticiones y recibe shutdown del servidor. La consola prepara su kernel, ejecuta startup, un comando y shutdown.
    A["Importar bootstrap y registrar componentes"] --> B["create: configuración y providers"]
    B --> C{"Runtime"}
    C --> D["HTTP: providers pendientes y startup"]
    D --> E["Preparar kernel HTTP y confirmar readiness"]
    E --> F["Atender peticiones"]
    F --> G["Shutdown solicitado por el servidor"]
    C --> H["CLI: preparar kernel"]
    H --> I["Providers pendientes y startup"]
    I --> J["Ejecutar comando"]
    J --> K["Shutdown en finally"]
```

Implementa el callback correspondiente cuando la aplicación posea un recurso que necesite preparación o cierre. El contenedor invoca callbacks síncronos y asíncronos y resuelve sus dependencias anotadas. Regístralos antes de que ocurra su evento. Una primera petición sin soporte de lifespan del servidor puede preparar el kernel HTTP bajo demanda, dejando sin ejecutar los callbacks de startup. Habilita el ciclo de vida del servidor cuando los callbacks preparen recursos.

**Errores y cierre.** Un callback de startup fallido interrumpe el arranque sin revertir recursos ya abiertos. Shutdown intenta todos los callbacks después de fallos ordinarios y conserva el primer error. En ASGI, un fallo de startup se comunica como `lifespan.startup.failed`; en RSGI se propaga desde la inicialización. Un fallo durante el cierre se comunica como `lifespan.shutdown.failed` en ASGI y se propaga desde el hook RSGI. En CLI, el startup queda fuera del `try/finally` del comando: si falla, no se ejecuta automáticamente shutdown. Tras un startup correcto, el comando sí tiene shutdown en `finally`, aunque falle su ejecución. Un cierre abrupto del proceso tampoco garantiza callbacks; cada recurso debe contemplar su propia limpieza.

```python
async def inspect_in_host(app):
    await app.boot()
    try:
        return app.config("app.name")
    finally:
        await app.aclose()


def release_owned_file(stream):
    stream.close()
```

### Recuperar bootstrap/lifespan.py

Los callbacks existentes permanecen en su módulo registrado; amplía el callback correspondiente cuando una funcionalidad gestione un recurso. Solo si esta aplicación carece de esa integración y la necesita, el generador opcional siguiente puede crear y conectar el módulo.

```bash
uv run orionis bootstrap:lifespan
```

El comando crea el stub local y asegura el import y la llamada a `register_lifespan_callbacks(app)` en `bootstrap/app.py`. Si `lifespan.py` ya existe, conserva sus callbacks y comprueba la función de registro; aun así, puede actualizar `app.py` para conectarla. No admite argumentos propios ni `--force`.

La aplicación debe poder importar su bootstrap para ejecutar el generador. Si se perdió un módulo de ciclo de vida referenciado, restaura primero la versión propia de la aplicación; el generador no es un requisito para una aplicación operativa ni una reparación de código de bootstrap inválido.

## Directorio `config/`

Los archivos de `config/` personalizan los subsistemas de la aplicación mediante dataclasses inmutables que heredan entidades del núcleo. En un arranque sin caché, Orionis reúne los ajustes programáticos y después los campos de las dataclasses locales. Los campos locales prevalecen sobre los programáticos dentro de cada sección, incluyendo el reemplazo de valores anidados. Las entidades del núcleo validan esos valores efectivos y completan los predeterminados omitidos. El nombre del archivo identifica la sección, por lo que `config/cache.py` corresponde a `cache`. Una instantánea compilada válida restaura la configuración guardada.

El núcleo registra [20 secciones de configuración](/es/application/configuration#configuration-sections). La plantilla SSR tiene 16 archivos locales y hereda `inertia`, `mcp`, `realtime` y `testing` del núcleo. El proyecto, su entorno y el bootstrap determinan los ajustes efectivos.

### `app.py`: identidad y entorno

Define nombre, entorno, depuración, localización y cifrado. `APP_NAME` utiliza `Orionis Application`; `APP_ENV`, `development`; `APP_DEBUG`, `True`; `APP_TIMEZONE`, `UTC`; y `APP_LOCALE`/`APP_FALLBACK_LOCALE`, `en`. También configura la ruta de traducciones y el cifrado `AES-256-GCM`. Una `APP_KEY` ausente o interpretada como `None` provoca la generación y persistencia de una clave; una clave existente debe ser válida para el cifrado.

### `auth.py`: identidad y autenticación

Selecciona `AUTH_GUARD=session` para la autenticación predeterminada y `AUTH_API_GUARD=token` para las credenciales bearer de API. También admite JWT opcional en `auth.jwt`, deshabilitado mediante `AUTH_JWT_ENABLED=False`. Habilitar JWT requiere el extra `orionis[jwt]`, ajustes de emisor, audiencia y cliente de confianza y configuración de claves de firma. `AUTH_MODEL=app.models.user.User` y `AUTH_USERNAME=email` seleccionan el modelo de identidad y el campo de acceso. SSR establece `/login` como redirección de sesión, mientras el núcleo utiliza `None`. Prepara por separado las tablas de identidad de aplicación y las tablas internas de autenticación. Continúa con [Autenticación](/es/authentication).

### `cache.py`: almacenes de caché

`CACHE_STORE=file` selecciona almacenamiento en archivos; `CACHE_FILE_PATH=storage/framework/cache/data` define su ubicación. También declara almacenes `memory`, `redis`, `memcached` y `database`. `CACHE_PREFIX` añade un prefijo a las claves: este archivo utiliza una cadena vacía como predeterminado; el núcleo utiliza `orionis`. Las conexiones externas necesitan su servicio disponible; declarar sus opciones no lo instala. Consulta [Caché](/es/cache).

### `database.py`: conexiones y motores

`DB_CONNECTION=sqlite` elige la conexión activa y `DB_DATABASE=database/database.sqlite` su archivo local. Declara además MySQL, PostgreSQL, Oracle, SQL Server y Redshift, con parámetros como `DB_HOST`, `DB_PORT`, `DB_USERNAME` y `DB_PASSWORD`. Sus puertos y opciones dependen del motor: Oracle admite servicio/SID/DSN/TNS; SQL Server define el driver ODBC; Redshift incluye SSL e IAM. Definir conexiones no crea bases externas ni ejecuta migraciones. Consulta [Conexiones](/es/database/connections).

### `filesystems.py`: discos de almacenamiento

`FILESYSTEM_DISK=local` selecciona el disco predeterminado. `LOCAL_PATH=storage/app/private` y `PUBLIC_PATH=storage/app/public` separan almacenamiento privado y público; `PUBLIC_URL=/static` define el prefijo público. También configura credenciales, región y destino de S3, Azure y GCS. Esas opciones no crean infraestructura cloud ni convierten los archivos privados en públicos. Consulta [Almacenamiento](/es/storage).

### `hashing.py`: contraseñas y costes

`HASH_DRIVER=argon2` selecciona Argon2id; `bcrypt` es la alternativa. `ARGON_MEMORY=65536` expresa memoria en KiB, `ARGON_THREADS=4` el paralelismo y `ARGON_TIME=3` las iteraciones. `BCRYPT_ROUNDS=12` controla el coste de bcrypt. Estos parámetros afectan al cálculo y comprobación de hashes, no al cifrado reversible configurado en `app.py`. Consulta [Hashing](/es/cryptography/hashing).

### `http.py`: políticas del servidor HTTP

Agrupa límites de cuerpos y multipart, WebSocket, proxies, hosts, CORS, CSRF y limitación de peticiones. `HTTP_MAX_BODY_SIZE` permite 16 MiB y `HTTP_MAX_CONCURRENT_REQUESTS`, 128. `TRUSTED_PROXIES` comienza con `127.0.0.1`. CORS HTTP usa `["*"]` por defecto en `CORS_ALLOW_ORIGINS`, `CORS_ALLOW_METHODS` y `CORS_ALLOW_HEADERS`, correspondientes a `allow_origins`, `allow_methods` y `allow_headers`. Las cabeceras expuestas conservan `[]` y `allow_credentials=False`. Consulta [CORS HTTP](/es/http/middleware#cors-http) para ajustar estas opciones. La limitación de peticiones está desactivada y CSRF activado por defecto. `HTTP_MONITOR_DISCONNECTS=False` controla la supervisión adicional durante el manejador; esta variable la consume el archivo local, mientras el núcleo conserva `False` como valor constante.

### `http_client.py`: HTTP saliente

Configura destinos salientes, clientes con nombre, tiempos de espera, pools de conexiones y límites de bytes. `HTTP_CLIENT_ALLOWED_ORIGINS` comienza vacío y `HTTP_CLIENT_CLIENTS` parte sin perfiles con nombre. Autoriza el origen de cada destino antes de enviar peticiones mediante el cliente HTTP. Sus conexiones siguen la propiedad del runtime HTTP, CLI o headless. Consulta el [cliente HTTP](/es/http-client) para conocer las API de transporte.

### `inertia.py`

Las [opciones de Inertia](/es/inertia/configuration) controlan recursos, traducciones y SSR opcional. Usa `withRouting(inertia=...)` para registrar páginas.

### `logging.py`: archivos y rotación

`LOG_CHANNEL=stack` y `LOG_LEVEL=info` seleccionan el canal y nivel. Aquí `stack` escribe un archivo simple, `storage/logs/stack.log`; no agrega otros canales. Hay alternativas `hourly`, `daily`, `weekly`, `monthly` y `chunked`. `LOG_PATH` modifica la ruta del canal activo; `LOG_RETENTION` indica cuántos archivos rotados conserva un canal con rotación por tiempo. Al superar ese número, la siguiente rotación elimina las copias más antiguas. Para rotación por tamaño, `LOG_MB_SIZE=10` y `LOG_FILES=5` definen tamaño y cantidad. Los archivos se generan según el canal utilizado.

### `mail.py`: transporte y remitente

La plantilla SSR utiliza `MAIL_MAILER=file` y guarda los mensajes de desarrollo en `MAIL_FILE_PATH=storage/mail`. Para utilizar SMTP, elige `MAIL_MAILER=smtp`, configura el servidor y las credenciales y sustituye `MAIL_FROM_ADDRESS=noreply@example.test` por tu remitente. Los ajustes iniciales utilizan `MAIL_PORT=587` y `MAIL_ENCRYPTION=TLS`. `MAIL_FROM_NAME` toma por defecto el nombre de la aplicación. Consulta [Correo](/es/mail).

### `mcp.py`: límites del protocolo MCP

`MCP_DEFAULT_PAGE_SIZE=50` y `MCP_MAX_PAGE_SIZE=100` controlan paginación. `MCP_MAX_REQUEST_SIZE` recurre a `HTTP_MAX_BODY_SIZE` y después a 1 MiB; la concurrencia recurre a `HTTP_MAX_CONCURRENT_REQUESTS` y después a 32. Son variables de entorno, no los valores efectivos de `http.py`. También limita suscripciones, búsqueda de herramientas y respuestas. Los servidores se registran en las rutas AI.

SSR hereda la configuración MCP nativa. Su valor inicial de `CORS_ALLOW_ORIGINS` está vacío. La plantilla Master también parte de una lista de orígenes MCP vacía. Añade explícitamente el origen del Inspector antes de conectarte desde el navegador. Utiliza orígenes HTTP(S) de confianza explícitos para clientes de navegador y revisa los ajustes efectivos de `mcp`. Consulta [Configuración MCP](/es/mcp/stdio-and-configuration#orígenes-http-permitidos).

### `openapi.py`

Define los [detalles del esquema y los metadatos de la API](/es/openapi/configuration). Registra la URL opcional de documentación mediante `docs` en `withRouting()`.

### `queue.py`: ejecución de trabajos

`QUEUE_CONNECTION=sync` ejecuta trabajos en el proceso que los despacha; las alternativas son `database` y `redis`. `QUEUE_TABLE=jobs` y `QUEUE_FAILED_TABLE=failed_jobs` nombran las tablas. Con el driver `database`, [`queue:migrate`](/es/queues/drivers-and-configuration#command-migrate) también prepara `jobs_unique` para las claves de unicidad. El worker propone `QUEUE_WORKER_CONCURRENCY=1`, `QUEUE_WORKER_TIMEOUT=60.0` segundos y `QUEUE_WORKER_TRIES=3`. Configurar un backend no inicia un worker. Consulta [Colas](/es/queues).

### `realtime.py`: invocaciones y grupos

Controla los límites de los hubs en tiempo real: `REALTIME_MAX_MESSAGE_SIZE=1048576` bytes, `REALTIME_MAX_CONCURRENT_INVOCATIONS=16` y `REALTIME_MAX_PENDING_CLIENT_INVOCATIONS=32` por conexión. `REALTIME_INVOCATION_TIMEOUT` y `REALTIME_CLIENT_RESULT_TIMEOUT` utilizan 30 segundos; `REALTIME_MAX_GROUPS_PER_CONNECTION=64` limita las membresías. Estas opciones regulan recursos y ejecución; no registran hubs ni configuran un broker externo. Consulta [Tiempo real](/es/realtime).

### `scheduler.py`: almacenamiento y ejecución de tareas

`TASKS_STORE=memory` utiliza almacenamiento del proceso; también hay Redis y base de datos. `TASKS_MAX_INSTANCES=1` limita instancias simultáneas por tarea, `TASKS_COALESCE=True` agrupa ejecuciones atrasadas y `TASKS_MISFIRE_GRACE_TIME=30` permite treinta segundos de retraso. `TASKS_REPLACE_EXISTING=True` conserva el reemplazo de identificadores existentes; `TASKS_JITTER=0` no añade demora aleatoria. Las definiciones de tareas y el arranque del scheduler se realizan aparte. Consulta [Programación de tareas](/es/console/task-scheduling).

### `session.py`: persistencia y cookie

`SESSION_DRIVER=memory` mantiene sesiones en el proceso; admite `file`, `database` y `cache`. `SESSION_LIFETIME=120` está expresado en minutos. `SESSION_FILES=storage/framework/sessions` corresponde al driver de archivos. La cookie predeterminada es `sessionid`, con `SESSION_HTTP_ONLY=True`, `SESSION_SECURE=False` y SameSite `lax`. La memoria de un worker no es un almacén compartido entre procesos. Consulta [Sesiones](/es/sessions).

### `testing.py`: descubrimiento y resultados

Configura el ejecutor de pruebas: `TESTING_START_DIR=tests`, `TESTING_FILE_PATTERN=test_*.py` y `TESTING_METHOD_PATTERN=test*` determinan el descubrimiento. `TESTING_VERBOSITY=2` corresponde al modo detallado, `TESTING_FAIL_FAST=False` permite continuar tras fallos y `TESTING_CACHE_RESULTS=False` desactiva la caché de resultados. Estas opciones no ejecutan pruebas durante el arranque de la aplicación. Consulta [Testing](/es/testing).

### `view.py`: plantillas Jinja2

`VIEW_PATHS=["resources/views"]` determina dónde buscar plantillas. `VIEW_CACHE_SIZE=400` limita la caché LRU en memoria: `0` la desactiva y `-1` elimina el límite. `VIEW_CACHE_PATH=storage/framework/views` habilita caché de bytecode en disco; `None` la desactiva. `APP_DEBUG=True` controla la recarga automática y `VIEW_AUTOESCAPE=True` activa escape HTML. Esto no significa que todas las vistas se compilen al iniciar. Consulta [Vistas](/es/views).

### `vite.py`

Configura el [manifiesto y el servidor de desarrollo de Vite](/es/views/vite) para los recursos de Jinja. Las páginas Inertia mantienen su propio manifiesto de cliente.

### Variables de entorno y predeterminados

`Env` resuelve inicialmente `.env` desde el directorio de trabajo actual. Los valores asignados en el archivo reemplazan las variables homónimas del proceso, salvo que se deshabilite la carga mediante `PYTHON_DOTENV_DISABLED`. `Env.get()` lee e interpreta el valor actual del proceso y utiliza su predeterminado cuando la clave está ausente. Ejecuta los comandos desde la raíz de la aplicación. `.env.reference` documenta las opciones y se conserva como referencia.

La caché de bootstrap guarda los ajustes resueltos. Un cambio aislado del entorno del proceso no invalida su huella de archivos. Invalida los datos compilados del bootstrap y reinicia los workers al desplegar valores nuevos que procedan de fuentes ajenas a los archivos vigilados.

Estos ejemplos pertenecen a los archivos examinados:

```python
# config/app.py
default_factory=lambda: Env.get("APP_DEBUG", True)

# config/cache.py
default_factory=lambda: Env.get("CACHE_PREFIX", "")
```

Si una variable no existe, se utiliza el segundo argumento. `APP_DEBUG=False` se interpreta como booleano y `CACHE_PREFIX=shop` aporta el prefijo `shop`. En cambio, `APP_DEBUG=` o `CACHE_PREFIX=` están definidos: el parser los convierte en `None`, no en sus predeterminados. Sus entidades rechazan ese valor por no tener el tipo requerido. Los literales `null`, `none`, `nil` y `nan` también representan `None`; los prefijos tipados permiten expresar otros valores. Revisa el tipo esperado antes de editar `.env`.

### Recuperar archivos de configuración

La recuperación de configuración es mantenimiento opcional para archivos realmente faltantes. Una aplicación operativa ya recibe los defaults del core y sus overrides; no regeneres configuración para seguir los ejemplos. Cuando sea necesario recuperar archivos, el CLI nativo ofrece:

```bash
uv run orionis bootstrap:config
```

Para recuperar únicamente `database.py`:

```bash
uv run orionis bootstrap:config database
```

El argumento opcional es el nombre del módulo sin `.py`. El comando consulta y valida el árbol de configuración de la rama oficial `master` del repositorio de esqueletos y complementa las secciones ausentes con las plantillas incluidas en el framework instalado. Necesita acceso de red para consultar ese catálogo. Una opción inexistente produce un error con los nombres disponibles.

Los archivos existentes se conservan y aparecen como `EXISTS`; los nuevos, como `CREATED`. No existe una opción `--force` para reemplazarlos. Esta recuperación no restaura personalizaciones eliminadas ni copia necesariamente la configuración de la rama original del stack. Cuando crea archivos, invalida las cachés compiladas pertinentes. La aplicación debe poder importar su bootstrap y crear su configuración para ejecutar el comando; no repara errores de sintaxis o valores inválidos que impidan ese arranque.

## Directorio database

Sus cuatro carpetas separan responsabilidades de persistencia:

| Carpeta | Concepto y ejemplo en SSR |
| --- | --- |
| `factories/` | Generan atributos de modelos para pruebas o datos de ejemplo. `UserFactory.definition()` prepara nombre, correo y estado; persistir exige una operación posterior y los campos obligatorios, como la contraseña ya hasheada. |
| `migrations/` | Expresan cambios del esquema: `up()` los aplica y `down()` define su reversión. Conserva las tablas de identidad y negocio en las migraciones de aplicación. Prepara las tablas internas de autenticación, caché, sesiones, colas y scheduler mediante sus comandos de almacenamiento. |
| `schemas/` | Definiciones de tablas con columnas, tipos y restricciones. Por ejemplo, `USERS_V1` es un `TableDefinition` utilizado por una migración. |
| `seeders/` | Insertan datos iniciales o de ejemplo. Se solicitan explícitamente con `migrate --seed`; revisa el seeder administrativo y sus credenciales antes de ejecutarlo. |

Estos schemas describen almacenamiento relacional; los de `app/http/schemas/` validan entradas. Amplía en [Factories y pruebas](/es/orm/factories), [Esquemas de base de datos](/es/database/schema) y [Migraciones y seeders](/es/database/migrations).

Ejecuta este ciclo solo en una base de datos desechable de pruebas con una migración pendiente. En la aplicación el migrador administra el historial.

```python
from database.factories.user_factory import UserFactory

sample = UserFactory().definition()
print(sorted(sample))


async def verify_migration(migration, assert_schema):
    await migration.up()
    try:
        await assert_schema()
    finally:
        await migration.down()
```

## Directorio resources

`resources/lang/` incluye `en.json` y `es.json`, diccionarios de traducción seleccionados según el locale y fallback configurados. El sistema también admite archivos agrupados como `es/messages.json`, aunque esa estructura no viene creada en SSR. Consulta [Localización](/es/localization).

`resources/views/` contiene plantillas Jinja: páginas, layouts, parciales y correos. Con los valores iniciales, `response.view("home.index")` busca `resources/views/home/index.html`. El motor realiza renderizado asíncrono y permite herencia de layouts e inclusión de parciales. Consulta [Vistas](/es/views).

```python
from orionis.http import response


async def render_home():
    return await response.view("home.index")
```

## Directorio routes

`withRouting()` admite seis contextos de archivos. La plantilla SSR registra `web`, `api` y `console`. Las [plantillas Inertia](/es/getting-started/installation#inertia-starter) ya registran `inertia="routes/pages.py"`. Añade ahí las rutas de tus páginas.

| Contexto | Archivo | Responsabilidad |
| --- | --- | --- |
| `web` | `routes/web.py` | Rutas HTTP del sitio y sus formularios. |
| `api` | `routes/api.py` | Rutas HTTP de la API. El prefijo se declara en las rutas, no lo añade el nombre del archivo. |
| `websocket` | `routes/websocket.py` | WebSockets y hubs, con middleware propios de conexión. |
| `console` | `routes/console.py` | Comandos declarados mediante la fachada Reactor. |
| `ai` | `routes/ai.py` | Registro de servidores MCP mediante la fachada Mcp. |
| `inertia` | `routes/pages.py` | [Páginas Inertia](/es/inertia/configuration) con sesión web. |

Cada contexto acepta una cadena, una lista de cadenas o `None`, sin admitir tuplas. Las listas conservan el orden y permiten dividir registros por dominio. Este ejemplo distribuye las rutas API en archivos de usuarios, productos y pedidos:

```python
app.withRouting(
    ai="routes/ai.py",
    api=[
        "routes/v1/users.py",
        "routes/v1/products.py",
        "routes/v1/orders.py",
    ],
    console="routes/console.py",
    web="routes/web.py",
    websocket="routes/websocket.py",
    health="/up",
)
```

Los tres archivos API son una organización propuesta: debes crearlos con sus declaraciones de rutas HTTP antes de usar el fragmento. La carpeta `v1` organiza los archivos; el prefijo de URL se declara en las rutas. Los archivos configurados se validan; registrar su ubicación no equivale a ejecutar inmediatamente todos sus manejadores.

`health` es distinto: acepta una cadena o `None` y representa la URL de salud, no un archivo ni una lista. Si falta o vale `None`, la aplicación utiliza `/up`. Consulta [Rutas HTTP](/es/http/routing) y [Servidores MCP](/es/mcp).

El argumento opcional `docs="/docs"` habilita [Swagger UI y el contrato OpenAPI](/es/openapi). Si omites `docs` o pasas `None`, Orionis deja desactivadas ambas rutas de documentación.

## Directorio storage

`storage/app/private/` es la raíz inicial del disco `local`, apropiada para documentos internos. Ese disco no proporciona URL pública. `storage/app/public/` es la del disco `public`, cuya URL inicial es `/static`; `asset()` utiliza este disco por defecto.

Al ejecutar `uv run orionis serve`, Orionis configura el montaje de la carpeta pública en Granian. No requiere un enlace simbólico. Otro servidor ASGI necesita su propia configuración de estáticos o un proxy. La ubicación privada no se publica mediante ese montaje. Consulta [Almacenamiento](/es/storage).

`storage/framework/` guarda artefactos según la configuración y el uso:

| Ubicación inicial | Contenido y generación |
| --- | --- |
| `bootstrap/config` | Configuración y metadatos de arranque/providers guardados por `create()` cuando la compilación necesita reconstruirse. |
| `bootstrap/routes` | Rutas compiladas al cargar las rutas del kernel HTTP. |
| `bootstrap/commands` | Metadatos de comandos al cargarse la consola. |
| `views/` | Bytecode Jinja al compilar plantillas, si está habilitada la caché de vistas. |
| `cache/data/` | Valores del store de caché en archivos cuando se utiliza. |
| `cache/testing/` | Resultados JSON sólo si `testing.cache_results` está activado. |

Las tres primeras entradas son archivos sin extensión dentro del path elegido por `compile()` en SSR. Los metadatos de providers no implican un directorio `services/` separado. La caché de vistas tiene su propia política, independiente de la instantánea de bootstrap. Consulta [Directorios y caché](/es/application/paths-and-caching).

`storage/logs/` recibe los registros según los canales configurados. Por ejemplo, el canal inicial `stack` usa `storage/logs/stack.log`; otros canales pueden rotar archivos o usar otra ruta. Consulta [Logging](/es/logging).

Aquí `asset` es la función asíncrona de plantillas proporcionada por el entorno activo de vistas.

```python
async def image_url(asset):
    return await asset("images/logo.svg")
```

## Directorio tests

Utiliza `TestCase` de Orionis para integrar assertions, pruebas síncronas/asíncronas e inyección del contenedor:

```python
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions and exception checks.
"""Verify project bootstrap settings."""

from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase

class TestProject(TestCase):
    """Verify the application bootstrap."""

    async def testApplication(self, app: IApplication) -> None:
        """Verify the configured root.

        Parameters
        ----------
        app : IApplication
            Application supplied by the test runner.

        Returns
        -------
        None
            Confirm the root matches the application base path.
        """
        self.assertEqual(app.path("root"), app.basePath)
```

Guárdalo, por ejemplo, en `tests/test_project.py` y ejecuta `uv run orionis tests`. El runner carga y prueba la aplicación existente. Sus convenciones iniciales son archivos `test_*.py` y métodos `test*`; recorre también subdirectorios sin `__init__.py`. Los patrones pueden ajustarse en `config/testing.py`. Consulta [Pruebas](/es/testing).

## Archivos de la raíz

El instalador genera `.env` con los ajustes de aplicación y servicios seleccionados. Conserva las credenciales en ese archivo local o en el entorno del despliegue. `.env.reference` documenta opciones adicionales. Los archivos de `config/` determinan cómo se consumen esas variables. Consulta [Configuración](/es/application/configuration).

`pyproject.toml` declara metadatos y dependencias; `uv.lock` registra su resolución y `.python-version` orienta la selección del intérprete. `uv sync` prepara la `.venv` del proyecto según esos archivos.

`uv run orionis ...` selecciona el CLI instalado con la dependencia del framework del proyecto. Resuelve `bootstrap.app` dentro de la aplicación actual, carga la instancia exportada `app` y ejecuta su ciclo de vida de consola. Ejecútalo desde la raíz del proyecto.

El archivo `reactor` del esqueleto es un punto de entrada de compatibilidad. Cambia el directorio de trabajo a la raíz de la aplicación y delega en `orionis.console.cli.main()`. Conserva esa delegación cuando lo utilices en integraciones. El framework instalado gestiona argumentos, ejecución del event loop, información de arranque, protección de MCP STDIO y códigos de salida.

```bash
uv run orionis list
uv run orionis tests
```

Para una integración que necesite el archivo de compatibilidad, `uv run python reactor tests` llega al mismo despachador. La herramienta independiente `orionis-installer` también proporciona un comando `orionis`. Selecciónala explícitamente con `uvx --from orionis-installer` al crear un proyecto. Consulta [Consola](/es/console).
