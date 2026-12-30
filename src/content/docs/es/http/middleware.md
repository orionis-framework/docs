---
title: "Middleware HTTP"
description: "Crea middleware HTTP, procesa peticiones y respuestas, registra clases globales o por ruta y comprende su orden de ejecución."
editUrl: true
lastUpdated: false
---

Un middleware intercepta una petición HTTP y puede ejecutar lógica antes y después del siguiente componente de la cadena: otro middleware o el controlador. Permite compartir comportamientos sin repetirlos en cada acción.

Sus usos habituales incluyen autenticación y autorización, condiciones de acceso, registro de peticiones, manipulación de encabezados y medición del tiempo de procesamiento. Cada middleware decide si continúa la cadena o devuelve una respuesta inmediatamente.

## Crear un middleware con el CLI

Integra la clase de middleware en el pipeline HTTP existente de tu aplicación. Si necesitas una clase nueva y su ruta de destino está libre, el generador es opcional; una clase existente solo necesita el comportamiento y registro correspondientes.

```bash
uv run orionis make:http-middleware global
```

El lanzador local `reactor` proporciona compatibilidad y delega en el mismo CLI.

```bash
uv run python reactor make:http-middleware global
```

Esto genera `app/http/middleware/global_middleware.py` con `GlobalMiddleware`. Algunos esqueletos ya lo incluyen. Utiliza **`uv run orionis ...`** para los comandos de aplicación.

El único argumento del comando es `name`: un texto posicional obligatorio, sin valor predeterminado. No hay opciones propias del generador; `-h` o `--help` muestran la ayuda.

Utiliza nombres en `snake_case`. El generador añade el sufijo `_middleware` al archivo y `Middleware` a la clase cuando falta, y permite subdirectorios:

| Nombre recibido | Clase | Archivo generado |
| --- | --- | --- |
| `global` | `GlobalMiddleware` | `app/http/middleware/global_middleware.py` |
| `timing` | `TimingMiddleware` | `app/http/middleware/timing_middleware.py` |
| `access/check_access` | `CheckAccessMiddleware` | `app/http/middleware/access/check_access_middleware.py` |

El destino corresponde a la ruta de aplicación `app_http_middleware`; si la personalizas, el generador utiliza esa ubicación. Crea los directorios intermedios, pero no sobrescribe archivos existentes. Usa nombres relativos válidos: no admite rutas absolutas ni segmentos `..`.

:::note
Escribir `GlobalMiddleware` como argumento produce `globalmiddleware.py`: el generador no separa las palabras de un nombre PascalCase. Usa `global` o `global_middleware` para obtener `global_middleware.py`.
:::

## Estructura de un middleware

La plantilla genera los imports públicos, una clase derivada de `BaseMiddleware` y un `handle()` que delega la petición. Este ejemplo conserva la delegación de la plantilla.

```python
from orionis.http import BaseMiddleware, NextCallable, Request, Response


class GlobalMiddleware(BaseMiddleware):
    """Delegate incoming HTTP requests."""

    async def handle(
        self,
        request: Request,
        call_next: NextCallable,
    ) -> Response:
        """
        Delegate the request without modifying it.

        Parameters
        ----------
        request : Request
            Incoming HTTP request.
        call_next : NextCallable
            No-argument callable for continuing the middleware chain.

        Returns
        -------
        Response
            Response returned by the next middleware or route handler.
        """
        return await call_next()
```

- **`BaseMiddleware`** define la base HTTP. Debes implementar `handle()`; su implementación base lanza `NotImplementedError`.
- **`async def handle()`** recibe la petición y su continuación, procesa la capa y devuelve una `Response`.
- **`request`** es la misma instancia de `Request` que reciben las capas siguientes. Puedes compartir datos de esa petición mediante `request.state`.
- **`NextCallable`** representa `Callable[[], Awaitable[Response]]`: se llama sin argumentos y su resultado debe esperarse.
- **`await call_next()`** ejecuta la siguiente capa o el manejador final. Cuando termina, devuelve su respuesta a este middleware.
- **`Response`** es la respuesta HTTP que debes devolver, tanto al continuar como al responder anticipadamente.

Este middleware delega sin modificar la petición ni la respuesta. No transmite por sí mismo la respuesta al cliente.

## Lógica previa y respuesta anticipada

Para preparar los ejemplos siguientes, genera sus archivos:

```bash
uv run orionis make:http-middleware client_context
uv run orionis make:http-middleware response_header
uv run orionis make:http-middleware timing
```

En `app/http/middleware/client_context_middleware.py`, exige una cabecera antes de continuar:

```python
from orionis.http import BaseMiddleware, NextCallable, Request, Response, response


class ClientContextMiddleware(BaseMiddleware):
    """Require a client identifier before dispatch."""

    async def handle(
        self,
        request: Request,
        call_next: NextCallable,
    ) -> Response:
        """Process the request and return the downstream or early response.

        Parameters
        ----------
        request : Request
            Incoming HTTP request.
        call_next : NextCallable
            No-argument asynchronous continuation.

        Returns
        -------
        Response
            Response returned to the preceding layer.
        """
        client_id = request.headers.get("X-Client-Id")
        if not client_id:
            return response.json(
                {"message": "X-Client-Id is required."},
                status_code=400,
            )

        request.state.client_id = client_id
        return await call_next()
```

El middleware recibe la petición, comprueba la cabecera y guarda el identificador en `request.state` para los componentes siguientes. Este ejemplo valida un dato de entrada; para autenticar una identidad utiliza los mecanismos de [autenticación](/es/authentication).

Si falta la cabecera, devuelve una respuesta JSON `400` sin ejecutar `call_next()`. Las capas posteriores y el controlador no se ejecutan. Los middleware anteriores que ya estaban esperando su continuación reciben esa respuesta y pueden ejecutar su lógica posterior.

## Lógica posterior a la siguiente capa

En `app/http/middleware/response_header_middleware.py`, captura la respuesta y modifica sus encabezados:

```python
from orionis.http import BaseMiddleware, NextCallable, Request, Response


class ResponseHeaderMiddleware(BaseMiddleware):
    """Add an application header to responses."""

    async def handle(
        self,
        request: Request,
        call_next: NextCallable,
    ) -> Response:
        """Process the request and return the downstream or early response.

        Parameters
        ----------
        request : Request
            Incoming HTTP request.
        call_next : NextCallable
            No-argument asynchronous continuation.

        Returns
        -------
        Response
            Response returned to the preceding layer.
        """
        response = await call_next()
        response.setHeader("X-Application", "Orionis")
        return response
```

`setHeader()` reemplaza el valor del encabezado y devuelve `None`; devuelve el objeto `response` después de modificarlo. La respuesta puede proceder del controlador o de otro middleware que haya interrumpido la cadena.

La lógica posterior se ejecuta cuando el control regresa desde `await call_next()`, antes del envío al cliente. No mide la entrega completa de una respuesta en streaming ni equivale a una tarea posterior al envío. Consulta [Respuestas](/es/http/responses) para otras operaciones admitidas.

## Lógica previa y posterior en un mismo middleware

En `app/http/middleware/timing_middleware.py`, mide la ejecución de las capas siguientes:

```python
from time import perf_counter
from orionis.http import BaseMiddleware, NextCallable, Request, Response


class TimingMiddleware(BaseMiddleware):
    """Measure downstream request processing."""

    async def handle(
        self,
        request: Request,
        call_next: NextCallable,
    ) -> Response:
        """Process the request and return the downstream or early response.

        Parameters
        ----------
        request : Request
            Incoming HTTP request.
        call_next : NextCallable
            No-argument asynchronous continuation.

        Returns
        -------
        Response
            Response returned to the preceding layer.
        """
        started_at = perf_counter()
        response = await call_next()
        elapsed_ms = (perf_counter() - started_at) * 1000
        response.setHeader("X-Process-Time-Ms", f"{elapsed_ms:.3f}")
        return response
```

El inicio del reloj ocurre antes de continuar; el cálculo y el encabezado se añaden al regresar. Así, el middleware envuelve la ejecución del siguiente componente. El valor incluye el trabajo de las capas posteriores y del manejador, hasta que devuelven su respuesta.

`started_at` es una variable local. El kernel puede reutilizar una instancia de middleware entre peticiones: conserva los datos de cada petición en variables locales o en `request.state`, durante la ejecución concurrente.

## Inyección de dependencias en middleware

Orionis construye los middleware mediante el contenedor, por lo que puedes recibir servicios anotados en `__init__`. En `app/services/duration_formatter.py`, define un servicio sin estado de petición:

```python
class DurationFormatter:
    """Format processing durations."""

    def milliseconds(self, seconds: float) -> str:
        """Format seconds as milliseconds.

        Parameters
        ----------
        seconds : float
            Elapsed duration in seconds.

        Returns
        -------
        str
            Milliseconds rounded to three decimal places.
        """
        return f"{seconds * 1000:.3f}"
```

En `app/http/middleware/timed_response_middleware.py`, solicita ese servicio en el constructor:

```python
from time import perf_counter

from app.services.duration_formatter import DurationFormatter
from orionis.http import BaseMiddleware, NextCallable, Request, Response


class TimedResponseMiddleware(BaseMiddleware):
    """Format downstream timing with an injected service."""

    def __init__(self, formatter: DurationFormatter) -> None:
        """Store the shared duration formatter.

        Parameters
        ----------
        formatter : DurationFormatter
            Stateless formatting service.

        Returns
        -------
        None
            Retain the injected dependency.
        """
        self._formatter = formatter

    async def handle(
        self,
        request: Request,
        call_next: NextCallable,
    ) -> Response:
        """Process the request and return the downstream or early response.

        Parameters
        ----------
        request : Request
            Incoming HTTP request.
        call_next : NextCallable
            No-argument asynchronous continuation.

        Returns
        -------
        Response
            Response returned to the preceding layer.
        """
        started_at = perf_counter()
        response = await call_next()
        response.setHeader(
            "X-Process-Time-Ms",
            self._formatter.milliseconds(perf_counter() - started_at),
        )
        return response
```

Por ejemplo, en `routes/api.py`:

```python
from app.http.middleware.timed_response_middleware import TimedResponseMiddleware
from orionis.http import JSONResponse, response
from orionis.support.facades import Route


async def timed_status() -> JSONResponse:
    """Return the sample route data.

    Returns
    -------
    JSONResponse
        JSON payload for this route.
    """
    return response.json({"status": "ok"})


Route.get("/timed-status", timed_status).middleware(TimedResponseMiddleware)
```

`GET /timed-status` devuelve el estado y el encabezado calculado con el servicio inyectado. `DurationFormatter` es concreto y autoconstruible; los contratos abstractos requieren su registro en el [contenedor](/es/application/container/bindings-and-invocation).

**`handle()` mantiene la firma `handle(request, call_next)`**. El kernel lo llama directamente; añadir un tercer parámetro de servicio no activa inyección. Usa el constructor para esos servicios y el parámetro `request` para los datos de la petición actual.

Las instancias se preparan durante el arranque y se reutilizan. Sus dependencias deben poder resolverse entonces y ser seguras para compartir entre peticiones. No solicites `Request` ni servicios que necesiten un scope HTTP activo en este constructor. Conserva temporizadores, usuarios y otros datos de cada petición en variables locales o en `request.state`.

## Registrar middleware globales

Para middleware que realmente sea global, amplía el registro existente antes del próximo startup de la aplicación; conserva los demás middleware y ajustes del bootstrap. El comportamiento particular de una ruta puede permanecer en ella. El fragmento referencia la instancia `app` existente:

```python
from app.http.middleware.global_middleware import GlobalMiddleware
from app.http.middleware.timing_middleware import TimingMiddleware

app.withMiddleware(
    GlobalMiddleware,
    TimingMiddleware,
)
```

Para registrar sólo uno, utiliza `app.withMiddleware(GlobalMiddleware)`. El método acepta clases como argumentos individuales, conserva su orden y evita registros duplicados. Pasa las clases sin instanciarlas.

El registro almacena la configuración; no ejecuta `handle()` en ese momento. Los middleware se incorporan a las rutas HTTP al compilarlas, y el kernel prepara sus instancias mediante el contenedor durante su arranque.

:::note[Alcance de los middleware globales]
Los globales de aplicación se ejecutan en las rutas HTTP que los incorporan, después de resolver la ruta y establecer el contexto API o WEB. Los controles internos de proxies, mantenimiento, seguridad, CORS y rate limit son capas previas del kernel.

Una respuesta anticipada del kernel, el `OPTIONS` automático o una ruta no resuelta con su posible fallback no pasan por estos middleware globales. Tampoco se agregan a las rutas WebSocket. Consulta los [flujos API y WEB](/es/http/routing#capas-autom%C3%A1ticas-de-api) para ver la diferencia.
:::

Si cambias el registro en una aplicación con configuración compilada, revisa la [invalidación de caché y el reinicio del proceso](/es/application/paths-and-caching).

En `bootstrap/app.py`, conserva los archivos de rutas existentes en el mismo registro. Completa la configuración antes de crear la aplicación.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```

## CORS HTTP

La configuración CORS HTTP utiliza estos valores por defecto:

```dotenv
CORS_ALLOW_ORIGINS="list:['*']"
CORS_ALLOW_METHODS="list:['*']"
CORS_ALLOW_HEADERS="list:['*']"
```

Corresponden a `allow_origins`, `allow_methods` y `allow_headers` de `Cors`. El comodín de métodos incluye `DELETE`, `GET`, `HEAD`, `OPTIONS`, `PATCH`, `POST`, `PUT` y `QUERY`. Para el comodín de cabeceras, las respuestas preflight reflejan la lista de cabeceras solicitadas cuando está presente.

Las listas vacías de estas tres opciones también se normalizan a `["*"]`. `expose_headers` conserva `[]` y `allow_credentials` conserva `False`. Si necesitas restringir métodos o cabeceras, declara sus valores explícitos. Por ejemplo, para permitir `GET` y `POST` JSON con una cabecera `Authorization`, añade o ajusta el campo `cors` de tu clase `BootstrapHTTP` en `config/http.py`:

```python
from dataclasses import dataclass, field
from orionis.foundation.config.http import HTTP, Cors


@dataclass(frozen=True, kw_only=True)
class BootstrapHTTP(HTTP):
    """Configure HTTP policies for the application."""

    cors: Cors | dict = field(
        default_factory=lambda: Cors(
            allow_origins=["*"],
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Content-Type", "Authorization"],
            allow_credentials=False,
        ),
    )
```

Conserva los demás campos de tu configuración existente. CORS forma parte de las capas internas del kernel; no necesitas registrarlo mediante `app.withMiddleware()`. Si utilizas cookies con credenciales entre orígenes, configura orígenes explícitos y `allow_credentials=True`: el framework rechaza combinar credenciales con `allow_origins=["*"]`.

Estos valores predeterminados pertenecen a HTTP. [WebSocket](/es/realtime/websocket) y [MCP](/es/mcp/stdio-and-configuration#orígenes-http-permitidos) utilizan sus propias políticas de origen. El núcleo `McpConfig` usa `[]` por defecto; configura explícitamente cada origen de navegador de confianza. Definir `CORS_ALLOW_ORIGINS` como `["*"]` provoca un error al validar MCP. En aplicaciones con MCP, declara orígenes explícitos en la variable compartida o configura cada protocolo por separado. Para cambiar la dirección del servidor utiliza [`serve --host`](/es/console/built-in-application#command-serve).

## Políticas HTTP incorporadas

La entidad `HTTP` reúne `security`, `proxies`, `rate_limit`, `cors`, `csrf`, `body_limits` y `websocket`. Configura esos campos en `config/http.py`; el kernel instala sus capas internas. Por ejemplo, integra estos campos en tu clase `BootstrapHTTP` existente, conservando las demás opciones de la aplicación:

```python
from dataclasses import dataclass, field

from orionis.foundation.config.http import HTTP, HTTPRateLimit, HTTPSecurity


@dataclass(frozen=True, kw_only=True)
class BootstrapHTTP(HTTP):
    """Configure HTTP policies for the application."""

    security: HTTPSecurity | dict = field(
        default_factory=lambda: HTTPSecurity(
            allowed_hosts=["localhost", "127.0.0.1", "api.example.com"],
        ),
    )
    rate_limit: HTTPRateLimit | dict = field(
        default_factory=lambda: HTTPRateLimit(
            rate_limit_enabled=True,
            rate_limit_requests=60,
            rate_limit_window_seconds=60,
        ),
    )
    monitor_disconnects: bool = True
```

Este ejemplo acepta los hosts indicados y limita cada IP de cliente resuelta a 60 peticiones admitidas en una ventana móvil de 60 segundos. Los valores explícitos prevalecen sobre los predeterminados del entorno. Reinicia los workers tras cambiar la configuración y actualiza el [bootstrap compilado](/es/application/paths-and-caching) cuando se utilice.

### Admisión de peticiones y orden de las políticas compartidas

Una política específica de endpoint puede responder antes de la admisión. El kernel reserva después un slot de ejecución local al worker. Si se agota la capacidad, devuelve `503` con `Retry-After: 1` antes de abrir un scope de petición. `HTTP_MAX_CONCURRENT_REQUESTS` tiene `128` como predeterminado.

Dentro de un scope admitido, el orden habitual es el siguiente.

1. Resolver la IP del cliente y el esquema mediante proxies de confianza.
2. Comprobar mantenimiento, con exenciones para la ruta de salud y los assets de páginas del framework.
3. Validar encabezados y Host.
4. Procesar preflight CORS o assets del framework.
5. Comprobar el framing declarado y el tamaño del cuerpo.
6. Aplicar el límite por IP, cuando está habilitado.
7. Resolver la ruta y crear `Request`.
8. Ejecutar las capas de contexto web o API y después los middleware de aplicación, grupo y ruta.

Las respuestas anticipadas finalizan el resto del pipeline. Los errores de framing de `Content-Length` reciben `400`; un cuerpo declarado demasiado grande recibe `413`. Los lectores aplican además sus límites de entrada y materialización. Consulta [datos y límites de la petición](/es/http/requests).

### Contextos automáticos web y API

| Perfil de ruta | Contexto preparado antes del middleware HTTP registrado |
| --- | --- |
| Web | Sesión, CSRF y después identidad de sesión. |
| API | Identidad bearer mediante `auth.api_guard`, inicialmente `token`, o la selección `.authGuard(...)` de la ruta. |
| `.public()` | Ejecución directa de la cadena de middleware registrados. |

La resolución de identidad admite invitados. Añade middleware de autenticación y autorización para exigir identidad o permisos. Una ruta pública conserva las políticas compartidas aplicables y sus middleware de aplicación, grupo y ruta. Excluir una clase con `.withOutMiddleware()` afecta a esa cadena registrada.

JWT es opcional y comienza deshabilitado. Después de configurar `auth.jwt.enabled` e instalar el extra `jwt`, selecciona `.authGuard("jwt")` en una ruta API no pública o establece `auth.api_guard="jwt"`. `AuthenticateJwtMiddleware` exige esa identidad. El arranque HTTP rechaza resolutores JWT en rutas web o públicas y guards que entren en conflicto con el pipeline de identidad de la ruta. En una ruta pública, el middleware genérico de identidad utiliza `auth.default` hasta que un resolutor explícito anterior establece otro guard. El arranque HTTP también rechaza una selección JWT implícita en esa cadena. La autenticación se resuelve al entrar la petición, por lo que los streams prolongados necesitan su propia política de expiración o revalidación. Consulta [autenticación](/es/authentication) para configurar sus servicios.

### Comprobaciones de host y proxy

`security.allowed_hosts` lee `ALLOWED_HOSTS`, inicialmente `[]`. La entidad también añade el hostname no local de `APP_URL` cuando está configurado. Una lista resultante vacía o el literal `"*"` deshabilita la lista de hosts; las comprobaciones de formato de cabeceras y Host duplicado siguen activas. Una entrada `"*.example.com"` admite tanto ese dominio como sus subdominios. Un host rechazado o cabeceras mal formadas producen `400`.

Con `allowed_hosts=["::1", "api.example.com"]`, el middleware valida la autoridad completa antes de comparar el host sin puerto. El navegador envía `Host: [::1]:8443` con corchetes para IPv6. Guarda `::1` sin corchetes en la lista. El puerto numérico admite valores de 0 a 65535. `Host: api.example.com:65536` o `Host: [::1]:443:80` producen `400` antes del despacho.

`proxies.trusted_proxies` consume `TRUSTED_PROXIES`, inicialmente `["127.0.0.1"]`. Admite direcciones IP y rangos CIDR. La normalización utiliza `X-Forwarded-For` y `X-Forwarded-Proto` cuando el peer inmediato es de confianza. La IP del cliente es el primer salto no confiable al recorrer la cadena de derecha a izquierda. El esquema admitido es `http` o `https`. Configura la red real de proxies y controla esos encabezados en el proxy. La IP resuelta identifica también el bucket del limitador. Consulta [proxies inversos de confianza](/es/deployment/reverse-proxies) para la configuración completa.

### Límites de peticiones y almacenamiento

Estas opciones pertenecen a `rate_limit` (`HTTPRateLimit`). Los límites numéricos deben ser enteros positivos; el backend es exactamente `"memory"` o `"redis"`.

| Campo | Variable de entorno | Predeterminado |
| --- | --- | --- |
| `rate_limit_enabled` | `RATE_LIMIT_ENABLED` | `False` |
| `rate_limit_requests` | `RATE_LIMIT_REQUESTS` | `100` |
| `rate_limit_window_seconds` | `RATE_LIMIT_WINDOW` | `60` segundos |
| `rate_limit_store` | `RATE_LIMIT_STORE` | `"memory"` |
| `rate_limit_max_keys` | `RATE_LIMIT_MAX_KEYS` | `10000` registros de clientes |
| `rate_limit_max_events` | `RATE_LIMIT_MAX_EVENTS` | `100000` marcas de peticiones admitidas |
| `rate_limit_redis_prefix` | `RATE_LIMIT_REDIS_PREFIX` | `"orionis:http:rate-limit"` |
| `rate_limit_redis_timeout_seconds` | `RATE_LIMIT_REDIS_TIMEOUT` | `1` segundo |

`rate_limit_redis` acepta una entidad `Redis` de `orionis.foundation.config.http` o un diccionario con `endpoint`, `port`, `db` y `password`. Sus valores leen `REDIS_HOST="127.0.0.1"`, `REDIS_PORT=6379`, `REDIS_DB=0` y `REDIS_PASSWORD=None`. Son las opciones del limitador HTTP; configurar caché o colas no cambia este limitador a Redis.

El backend de memoria pertenece al worker y rechaza intentos cuando se agota la cuota del cliente o su capacidad total. Redis coordina workers que comparten conexión y prefijo. Usa un prefijo propio cuando varias aplicaciones independientes comparten Redis. Si no se puede resolver la IP, esta capa omite la petición.

Una cuota agotada devuelve `429` con `Retry-After` igual a la ventana configurada. Un fallo de conexión o comando Redis devuelve `503` con `Retry-After: 1`; no cambia a una cuota independiente en memoria. Es una política global por IP, no una cuota por usuario autenticado o por ruta. El preflight CORS y otras respuestas tempranas pueden terminar antes del limitador.

### Opciones CORS

Además de las tres listas mostradas arriba, `Cors` acepta:

| Campo | Variable de entorno | Predeterminado | Efecto |
| --- | --- | --- | --- |
| `allow_origin_regex` | `CORS_ALLOW_ORIGIN_REGEX` | `None` | Coincidencia completa con una expresión regular para permitir un origen. |
| `expose_headers` | `CORS_EXPOSE_HEADERS` | `[]` | Cabeceras de respuesta que puede leer JavaScript. |
| `allow_credentials` | `CORS_ALLOW_CREDENTIALS` | `False` | Emitir la cabecera de credenciales. |
| `max_age` | `CORS_MAX_AGE` | `600` | Duración del caché preflight en segundos; `None` omite la cabecera. |

Las variables de las listas son `CORS_ALLOW_ORIGINS`, `CORS_ALLOW_METHODS` y `CORS_ALLOW_HEADERS`. Un preflight permitido requiere `OPTIONS`, `Origin` y `Access-Control-Request-Method` y recibe `204` con los encabezados de permiso configurados. Otros `OPTIONS` reciben del kernel el inventario de métodos con estado `200` y `Allow`. El navegador comprueba si los métodos y encabezados anunciados permiten su operación. Un origen rechazado recibe la respuesta sin el encabezado allow-origin. La autenticación y autorización de la ruta siguen sus comprobaciones propias.

### Tokens CSRF para peticiones WEB

La capa automática WEB utiliza `csrf` (`HTTPCsrf`) con estos valores:

| Campo | Variable de entorno | Predeterminado |
| --- | --- | --- |
| `enabled` | `CSRF_ENABLED` | `True` |
| `token_length` | `CSRF_TOKEN_LENGTH` | `32` bytes aleatorios; mínimo `32` |
| `session_key` | `CSRF_SESSION_KEY` | `"_csrf_token"` |
| `xsrf_cookie` | `CSRF_XSRF_COOKIE` | `False` |
| `cookie_name` | `CSRF_COOKIE_NAME` | `"XSRF-TOKEN"` |
| `cookie_secure` | `CSRF_COOKIE_SECURE` | `False`; se activa automáticamente en peticiones HTTPS |
| `cookie_same_site` | `CSRF_COOKIE_SAME_SITE` | `"lax"`; también admite `"strict"` y `"none"` |
| `cookie_path` | `CSRF_COOKIE_PATH` | `"/"` |
| `cookie_domain` | `CSRF_COOKIE_DOMAIN` | `None` |

`GET`, `HEAD`, `OPTIONS` y `TRACE` no comparan un token enviado. Los demás métodos WEB, incluido `QUERY`, deben enviar el token de sesión mediante `X-CSRF-Token`, después `X-XSRF-Token`, o un campo de formulario `_csrf` / `csrf_token`. Los cuerpos JSON deben usar cabecera. Las cabeceras se inspeccionan antes de parsear el formulario. Un token ausente o incorrecto lanza `CSRFTokenMismatchException` y normalmente produce `419`.

Para leer un campo de formulario, Orionis compara solo el tipo de medio antes del primer punto y coma, sin distinguir mayúsculas. Por ejemplo, `Content-Type: Multipart/Form-Data; boundary=AaB03x` conserva `AaB03x` al leer las partes de la petición. También se admiten formularios URL-encoded. Mencionar un formulario en un parámetro de otro tipo, como `application/json; note="multipart/form-data"`, no activa la lectura del formulario. Con JSON envía el token en una cabecera.

Incluye `{% csrf %}` en los formularios HTML, como muestra [sesiones](/es/sessions). Con `xsrf_cookie=True`, JavaScript puede leer la cookie XSRF separada y copiar su token a `X-XSRF-Token`; la petición también debe enviar la cookie de sesión. La cookie XSRF no es HttpOnly de forma intencional. Utilizar `cookie_same_site="none"` con esta cookie exige `cookie_secure=True` en la configuración. El login reemplaza el token, el logout elimina la sesión y regenerar solo el identificador conserva sus datos y token.

### Monitorizar desconexiones del cliente

`HTTP.monitor_disconnects` tiene `False` como predeterminado en la entidad del núcleo. La plantilla `config/http.py` consume `HTTP_MONITOR_DISCONNECTS` para ese campo. Actívalo mediante esa configuración para supervisar desconexiones durante los manejadores HTTP ordinarios y cancelarlos de forma proactiva. La aplicación captura el valor durante `create()`. La cancelación del servidor se propaga en ambos modos; SSE también administra su propia detección de desconexión durante el stream. Libera recursos en `finally` y no supongas que desconectar un cliente cancela automáticamente el trabajo ordinario cuando la monitorización está deshabilitada.

## Asignar middleware a una ruta

En el archivo registrado como API, normalmente `routes/api.py`, importa las clases y utiliza `.middleware(...)`:

```python
from app.http.middleware.client_context_middleware import ClientContextMiddleware
from app.http.middleware.response_header_middleware import ResponseHeaderMiddleware
from orionis.http import JSONResponse, Request, response
from orionis.support.facades import Route


async def client_profile(request: Request) -> JSONResponse:
    """Return the sample route data.

    Parameters
    ----------
    request : Request
        Incoming request with middleware state.

    Returns
    -------
    JSONResponse
        JSON payload for this route.
    """
    return response.json({"client_id": request.state.client_id})


Route.get("/client", client_profile).middleware(
    ClientContextMiddleware,
    ResponseHeaderMiddleware,
)
```

`GET /client` sin `X-Client-Id` recibe el JSON `400` del primer middleware. Con `X-Client-Id: demo`, el manejador devuelve `{"client_id": "demo"}` y el segundo middleware añade `X-Application: Orionis`.

Una clase registrada únicamente en esta ruta no se añade a las demás. `.middleware()` admite una o varias clases; también puedes pasar una lista o tupla de clases.

En `routes/api.py`, deja pública la comprobación de estado y selecciona el guard de token solo para la acción privada. Ambos controladores pertenecen a tu aplicación.

```python
Route.get("/api/status", status).public()
Route.get("/api/me", profile).authGuard("token")
```

### Middleware en grupos de rutas

Este es un ejemplo alternativo de `routes/api.py`, con dos rutas que comparten la misma condición:

```python
from app.http.middleware.client_context_middleware import ClientContextMiddleware
from app.http.middleware.response_header_middleware import ResponseHeaderMiddleware
from orionis.http import JSONResponse, Request, response
from orionis.support.facades import Route


async def profile(request: Request) -> JSONResponse:
    """Return the sample route data.

    Parameters
    ----------
    request : Request
        Incoming request with middleware state.

    Returns
    -------
    JSONResponse
        JSON payload for this route.
    """
    return response.json({"client_id": request.state.client_id})


async def orders(request: Request) -> JSONResponse:
    """Return the sample route data.

    Parameters
    ----------
    request : Request
        Incoming request with middleware state.

    Returns
    -------
    JSONResponse
        JSON payload for this route.
    """
    return response.json({"client_id": request.state.client_id, "orders": []})


Route.group(
    prefix="/client",
    middleware=[ClientContextMiddleware, ResponseHeaderMiddleware],
    routes=[
        Route.get("/profile", profile),
        Route.get("/orders", orders),
    ],
)
```

Ambas rutas, `/client/profile` y `/client/orders`, heredan los middleware del grupo en el orden declarado. Así evitas repetir la configuración. Los grupos interiores heredan primero las capas de sus padres; consulta [Grupos y grupos anidados](/es/http/routing#grupos-y-grupos-anidados).

Excluye el middleware opcional de medición de tiempo para una sola comprobación de estado dentro del grupo.

```python
Route.group(
    prefix="/ops",
    middleware=[MeasureTime],
    routes=[
        Route.get("/health", health).withOutMiddleware(MeasureTime),
        Route.get("/summary", summary),
    ],
)
```

### Elegir el alcance

| Alcance | Cuándo utilizarlo | Registro |
| --- | --- | --- |
| Aplicación | Comportamiento común a las rutas HTTP, como medición de tiempos. | `app.withMiddleware(...)` |
| Grupo | Varias rutas comparten una condición o política. | `Route.group(middleware=..., routes=[...])` |
| Ruta | La condición corresponde a un endpoint concreto. | `Route.get(...).middleware(...)` |

Cuando coinciden, se combinan los niveles. Para excluir una clase explícita utiliza `.withOutMiddleware(Clase)` en una ruta o `without_middleware=[Clase]` en un grupo. Las exclusiones se aplican por clase exacta y pueden quitar también un middleware global; no eliminan las capas internas de sesión, CSRF, identidad ni los controles compartidos del kernel.

## Orden de ejecución y encadenamiento

Orionis construye la cadena con este orden de entrada:

**Globales de aplicación → grupo exterior → grupo interior → ruta → manejador.**

El compilador conserva la primera aparición de cada clase y elimina duplicados, después de aplicar las exclusiones. Usa argumentos ordenados, listas o tuplas cuando el orden importe.

Imagina tres middleware con lógica previa y posterior: A es global, B pertenece al grupo y C a la ruta. Si todos continúan y no hay excepciones, el recorrido es:

```mermaid
flowchart TD
    accTitle: Orden de entrada y retorno de una cadena de middleware HTTP
    accDescr: La petición entra por A, B y C antes de llegar al controlador. Cada capa espera a la siguiente. Al devolver la respuesta, se ejecuta la lógica posterior de C, luego B y finalmente A.
    P["Petición"] --> A["A: antes"]
    A --> B["B: antes"]
    B --> C["C: antes"]
    C --> H["Controlador"]
    H --> CR["C: después"]
    CR --> BR["B: después"]
    BR --> AR["A: después"]
    AR --> R["Respuesta"]
```

Cada `await call_next()` deja pendiente la capa actual mientras ejecuta las siguientes. Cuando termina el controlador, primero se reanuda la capa más cercana a él; por eso el retorno invierte el orden de entrada.

Si B responde sin continuar, C y el controlador se omiten, pero A recibe la respuesta de B y puede ejecutar su lógica posterior.

## Consideraciones de implementación

- Implementa `handle()` con `async def` y devuelve una `Response` válida. Para una respuesta JSON anticipada utiliza `response.json(...)`, como en el ejemplo.
- Llama a `call_next()` sin argumentos y espéralo con `await`. Cada continuación sólo se puede consumir una vez; repetirla produce `RuntimeError`, incluso si el primer intento lanzó una excepción.
- Comparte datos propios mediante `request.state`. El resto de la cadena recibe ese mismo objeto `Request`; los métodos de respuesta, como `setHeader()`, actúan sobre la respuesta que devolverás.
- Las instancias pueden atender varias peticiones. No guardes en `self` datos de la petición, su usuario, la respuesta o el inicio de su medición.
- Si una capa posterior lanza una excepción, no se ejecutan las instrucciones normales que siguen a `await call_next()`. Utiliza `try/finally` para liberar recursos que posea el middleware; las capas HTTP y el kernel delegan el tratamiento del fallo al sistema de [Excepciones](/es/http/exceptions).
