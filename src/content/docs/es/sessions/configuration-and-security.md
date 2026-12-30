---
title: "Cookies, renovación y ciclo seguro"
description: "Configura todos los parámetros de sesión, controla cookies y expiración y aprende cuándo rotar o invalidar la sesión HTTP."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Puedes declarar la configuración de sesiones en el archivo opcional `config/session.py`, mediante `BootstrapSession`. Sus campos heredan la validación de `orionis.foundation.config.session.Session` y leen las variables de entorno al construir la configuración de la aplicación.

Configura el almacenamiento y la cookie antes de arrancar los workers. El gestor conserva esos valores durante su vida útil; cambiar una variable de entorno no reconfigura una petición que ya está en curso.

## Preparar la configuración sin confundirla con los datos

Usa la [aplicación local de sesiones](/es/sessions#session-demo): no necesitas una tabla de usuarios ni iniciar sesión para este recorrido. Una **cookie** viaja con el navegador y contiene un identificador; el **almacén** del servidor conserva los datos asociados a ese identificador. `config/session.py` configura ese mecanismo: no contiene los valores de una sesión concreta.

El archivo es **opcional**. Sin él, el core construye `Session` con sus variables `SESSION_*`. Tanto el core como `BootstrapSession` utilizan `memory` si `SESSION_DRIVER` no está definido. Una aplicación puede seleccionar `file` mediante su `.env`, como hace nuestra receta: ese valor explícito no cambia el predeterminado del core. Confirma la configuración de tu proyecto antes de asumir un driver.

Si no existe `config/session.py` y quieres editarlo en Python, ejecútalo desde la raíz de la aplicación:

```bash
uv run orionis bootstrap:config session
```

Si ya existe, modifica sus campos; conserva una sola clase de configuración. Esta versión completa muestra las dieciséis opciones y sus variables. `SessionConfig` es un alias para la **configuración**, distinto de la fachada `Session` utilizada después para manipular datos:

```python
from dataclasses import dataclass, field
from orionis.environment import Env
from orionis.foundation.config.session import (
    SameSitePolicy,
    Session as SessionConfig,
    SessionDriver,
)


@dataclass(frozen=True, kw_only=True)
class BootstrapSession(SessionConfig):
    """Configure session storage and its browser cookie from environment values."""

    driver: str | SessionDriver = field(
        default_factory=lambda: Env.get("SESSION_DRIVER", SessionDriver.MEMORY),
    )
    lifetime: int = field(default_factory=lambda: Env.get("SESSION_LIFETIME", 120))
    expire_on_close: bool = field(
        default_factory=lambda: Env.get("SESSION_EXPIRE_ON_CLOSE", False),
    )
    track_previous_url: bool = field(
        default_factory=lambda: Env.get("SESSION_TRACK_PREVIOUS_URL", True),
    )
    renewal_interval: int = field(
        default_factory=lambda: Env.get("SESSION_RENEWAL_INTERVAL", 0),
    )
    files: str | None = field(
        default_factory=lambda: Env.get("SESSION_FILES", "storage/framework/sessions"),
    )
    connection: str | None = field(
        default_factory=lambda: Env.get("SESSION_DB_CONNECTION", None),
    )
    table: str | None = field(
        default_factory=lambda: Env.get("SESSION_DB_TABLE", "sessions"),
    )
    cache: str | None = field(
        default_factory=lambda: Env.get("SESSION_CACHE_STORE", None),
    )
    cookie: str = field(default_factory=lambda: Env.get("SESSION_COOKIE", "sessionid"))
    path: str = field(default_factory=lambda: Env.get("SESSION_PATH", "/"))
    domain: str | None = field(default_factory=lambda: Env.get("SESSION_DOMAIN", None))
    secure: bool = field(default_factory=lambda: Env.get("SESSION_SECURE", False))
    http_only: bool = field(default_factory=lambda: Env.get("SESSION_HTTP_ONLY", True))
    same_site: str | SameSitePolicy = field(
        default_factory=lambda: Env.get("SESSION_SAME_SITE", SameSitePolicy.LAX.value),
    )
    partitioned: bool = field(default_factory=lambda: Env.get("SESSION_PARTITIONED", False))
```

El recorrido es `.env` → `Env.get(...)` → entidad validada → gestor de sesiones. No necesitas `cast()` en el archivo de aplicación: no convierte los valores en tiempo de ejecución. Un valor fijado directamente en Python prevalece sobre el valor de entorno de ese campo. Con `Application.withConfigSession(...)`, una configuración local descubierta para la misma sección tiene prioridad; evita definir dos fuentes que compitan.

Después de cambiar configuración reinicia los workers. Si utilizas configuración compilada, aplica también el [flujo de invalidación del arranque](/es/getting-started/architecture-and-lifecycle); un gestor ya creado conserva su almacén y su política de cookie.

Integra estas opciones en el arranque existente. Conserva los demás registros y la única llamada final que crea la aplicación.

```python
from orionis.foundation.contracts.application import IApplication



def configure(app: IApplication):
    return app.withConfigSession(lifetime=120)
```

## Todas las opciones de configuración

Los valores siguientes son los predeterminados del core y de la plantilla sin overrides de entorno. La receta local de esta página selecciona `file` explícitamente.

### Almacenamiento y duración

| Campo y variable de entorno | Tipo Python | Predeterminado | Función |
|---|---|---|---|
| `driver` · `SESSION_DRIVER` | `str` o `SessionDriver` | `"memory"` | Almacén del servidor: `memory`, `file`, `database` o `cache`. También admite miembros de `SessionDriver` al configurar en Python. |
| `lifetime` · `SESSION_LIFETIME` | `int` | `120` | Duración en **minutos** de un registro desde su última persistencia. Entero mayor que cero. |
| `expire_on_close` · `SESSION_EXPIRE_ON_CLOSE` | `bool` | `False` | Si es `True`, omite `Max-Age` y emite una cookie de sesión del navegador. El registro del servidor sigue sujeto a `lifetime`. |
| `renewal_interval` · `SESSION_RENEWAL_INTERVAL` | `int` | `0` | Intervalo en **segundos** para renovar datos escalares sin cambios. `0` renueva en cada guardado de una sesión activa. |
| `track_previous_url` · `SESSION_TRACK_PREVIOUS_URL` | `bool` | `True` | `SessionManager.tracksPreviousUrl` expone esta opción como booleano de solo lectura. El middleware recuerda la URL de una navegación GET/HEAD con respuesta 200–299, excluyendo AJAX y peticiones que solicitan JSON. |
| `files` · `SESSION_FILES` | `str` o `None` | `"storage/framework/sessions"` | Directorio del driver `file`. Una ruta relativa se resuelve desde la raíz del proyecto. Usa una ruta no vacía cuando selecciones ese driver. |
| `connection` · `SESSION_DB_CONNECTION` | `str` o `None` | `None` | Conexión de base de datos del driver `database`; `None` usa la predeterminada. |
| `table` · `SESSION_DB_TABLE` | `str` o `None` | `"sessions"` | Tabla del driver `database`. |
| `cache` · `SESSION_CACHE_STORE` | `str` o `None` | `None` | Store del driver `cache`; `None` usa el store de caché predeterminado. |

[`session:migrate`](/es/database/commands#session-migrate) prepara la tabla SQL de sesiones configurada antes de recibir peticiones. Usa `SESSION_DB_CONNECTION` y `SESSION_DB_TABLE` aunque otro driver de sesiones esté activo, conserva las sesiones existentes y no admite `--database`.

Consulta [almacenes y concurrencia](/es/sessions/stores-and-concurrency) para elegir el driver y preparar sus dependencias.

### Identidad y alcance de la cookie

| Campo y variable de entorno | Tipo Python | Predeterminado | Función |
|---|---|---|---|
| `cookie` · `SESSION_COOKIE` | `str` | `"sessionid"` | Nombre de la cookie que contiene el identificador de sesión. Debe ser un nombre de cookie válido. |
| `path` · `SESSION_PATH` | `str` | `"/"` | Ruta de la cookie; debe comenzar por `/`. |
| `domain` · `SESSION_DOMAIN` | `str` o `None` | `None` | Omite `Domain` y limita la cookie al host que la emite. Un dominio explícito debe ser una cadena no vacía, sin punto inicial/final ni puntos consecutivos. |

### Política de seguridad

| Campo y variable de entorno | Tipo Python | Predeterminado | Función |
|---|---|---|---|
| `secure` · `SESSION_SECURE` | `bool` | `False` | Añade `Secure` para restringir el envío de la cookie a HTTPS. |
| `http_only` · `SESSION_HTTP_ONLY` | `bool` | `True` | Añade `HttpOnly` para impedir la lectura de la cookie de sesión desde JavaScript. |
| `same_site` · `SESSION_SAME_SITE` | `str` o `SameSitePolicy` | `"lax"` | Política `lax`, `strict` o `none`. En Python también admite `SameSitePolicy`. `none` exige `secure=True`. |
| `partitioned` · `SESSION_PARTITIONED` | `bool` | `False` | Añade el atributo `Partitioned` a la cookie cuando se activa. No cambia el driver ni separa los registros del servidor. |

Los campos booleanos deben ser booleanos reales en la configuración de Python. `renewal_interval` debe ser un entero entre `0` y `lifetime * 60 - 1`. Los nombres de driver y las políticas SameSite se normalizan a minúsculas.

Los valores `None` de las tablas son valores de Python: conserva el predeterminado si no necesitas configurar ese campo. Evita establecer un dominio o una conexión vacíos en el archivo de configuración.

### Dar a cada variable el tipo correcto

Los prefijos de `Env` forman parte de la configuración, no del valor final de la cookie. Usa `int:120` para un entero, `bool:false` para un booleano y `null` para `None`.

Los bloques de entorno siguientes son referencias para cambios deliberados del componente, no requisitos de estos ejercicios. Conserva la configuración efectiva actual; no copies un bloque encima del entorno ni cambies la base predeterminada, las sesiones o la política de autenticación para reproducir una muestra.

```dotenv
SESSION_LIFETIME=int:120
SESSION_RENEWAL_INTERVAL=int:300
SESSION_SECURE=bool:false
SESSION_DOMAIN=null
```

`SESSION_LIFETIME` se mide en **minutos**: `120` son dos horas. `SESSION_RENEWAL_INTERVAL` se mide en **segundos**: `300` son cinco minutos. Para una duración de un minuto, el intervalo máximo válido es `59`; `60` se rechaza. El intervalo no cambia la duración de la cookie a cinco minutos.

Para la política SameSite `none`, escribe **`SESSION_SAME_SITE=str:none`**: `Env` interpreta el literal sin prefijo `none` como `None`, que no es una política válida. Igualmente, si necesitas un nombre que parezca un número, `SESSION_COOKIE=str:123` mantiene texto; `SESSION_COOKIE=123` produce un entero y se rechaza. No uses `str:false` para una opción booleana: sigue siendo texto.

| Configuración inválida | Motivo |
| --- | --- |
| `SESSION_LIFETIME=int:0` | La duración debe ser mayor que cero. |
| `SESSION_RENEWAL_INTERVAL=int:7200` con lifetime 120 | El intervalo debe ser menor que los 7200 segundos de duración. |
| `SESSION_SAME_SITE=str:none` y secure falso | El core exige secure verdadero para esa política. |
| Dominio o conexión como cadena vacía | Debe ser `None` o un nombre no vacío. |
| `SESSION_FILES=null` con driver `file` | El gestor necesita una ruta real para construir ese almacén; conserva su ruta predeterminada. |

Los errores de tipos y rangos se deben corregir en configuración. No los captures para continuar con otra cookie o con un almacén diferente sin indicarlo.

## Ejemplo de configuración

### Practicar con archivos y HTTP local

Este bloque documenta un perfil de despliegue local opcional; no lo copies sobre la `.env` existente ni cambies su driver o política de cookies solo para ejecutar un controlador. `file` conserva los datos entre recargas del proceso en la misma máquina. La carpeta se resuelve desde la raíz de la aplicación y debe ser escribible por el proceso; no la publiques como archivos estáticos.

```dotenv
SESSION_DRIVER=file
SESSION_FILES=storage/framework/sessions
SESSION_LIFETIME=int:120
SESSION_EXPIRE_ON_CLOSE=bool:false
SESSION_RENEWAL_INTERVAL=int:300
SESSION_TRACK_PREVIOUS_URL=bool:true
SESSION_COOKIE=orionis_session_demo
SESSION_PATH=/
SESSION_DOMAIN=null
SESSION_SECURE=bool:false
SESSION_HTTP_ONLY=bool:true
SESSION_SAME_SITE=lax
SESSION_PARTITIONED=bool:false
```

No necesitas `session:migrate` para `file`. El driver `memory` también permite experimentar, pero sus registros pertenecen a un proceso y se pierden al reiniciarlo; otro worker no comparte ese diccionario. Para SQL, caché y despliegues con varios procesos o hosts, elige el alcance apropiado en [almacenes y concurrencia](/es/sessions/stores-and-concurrency).

### Ajustar la cookie de un sitio servido por HTTPS

Con HTTPS ya operativo, esta variante utiliza una cookie limitada al host, una duración de 30 minutos y los atributos correspondientes. Mantén el almacén que hayas elegido para tu despliegue:

```dotenv
SESSION_COOKIE=__Host-sessionid
SESSION_PATH=/
SESSION_DOMAIN=null
SESSION_SECURE=bool:true
SESSION_HTTP_ONLY=bool:true
SESSION_SAME_SITE=lax
SESSION_PARTITIONED=bool:false
SESSION_LIFETIME=int:30
SESSION_RENEWAL_INTERVAL=int:300
SESSION_EXPIRE_ON_CLOSE=bool:false
```

El prefijo `__Host-` exige `Secure`, `Path=/` y ausencia de `Domain` en navegadores que lo reconocen. `HttpOnly` impide leer esa cookie desde JavaScript; las peticiones `fetch` aún pueden enviarla. `SameSite` controla el envío entre sitios. Si necesitas `Partitioned`, configura también `Secure`; emitirlo no demuestra que el navegador lo acepte. Consulta [los atributos de Set-Cookie en MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie).

La entidad del core valida tipos, nombres y `SameSite=none` con secure; no comprueba todas las reglas de prefijos ni activa Secure al seleccionar Partitioned. Comprueba la cookie aceptada en las herramientas del navegador. Cambiar el nombre, dominio o ruta también cambia qué cookie recibe cada petición: planifica la transición de las sesiones existentes.

Elige `strict` si el flujo debe restringir más las navegaciones entre sitios; comprueba antes enlaces de entrada y flujos de login. Para un caso que necesite `none`, utiliza `SESSION_SAME_SITE=str:none` junto con HTTPS y `SESSION_SECURE=bool:true`. Mantén CSRF para los cambios autenticados mediante cookies. Estos ajustes necesitan una política de acceso y un almacén adecuados; no constituyen una garantía absoluta de seguridad.

## Cómo transcurre una petición

El middleware de sesiones está integrado en la cadena normal de rutas **WEB**. Restaura el registro, envejece los datos flash, publica la sesión como `request.state.session` y registra `ISession` en el contenedor de la petición. Después permite ejecutar los demás middleware y el controlador.

Al recibir la respuesta aplica los datos flash adjuntos, actualiza la URL de navegación cuando corresponde y guarda la sesión antes de enviar la respuesta.

```mermaid
flowchart TD
    accTitle: Ciclo de sesión HTTP en Orionis
    accDescr: Una ruta WEB restaura estado, procesa el controlador y guarda o invalida antes de enviar la respuesta.
    A["WEB request: session cookie"] --> B["Restore valid record or create lazy session"]
    B --> C["Age flash data and bind ISession to request scope"]
    C --> D["CSRF, identity, route middleware and controller"]
    D --> E["Apply response flash and record eligible navigation"]
    E --> F{"Invalidated?"}
    F -- Yes --> G["Delete record and expire cookie"]
    F -- No --> H{"Active and persistence needed?"}
    H -- No --> I["Return response without session renewal"]
    H -- Yes --> J["Rotate ID if requested, then persist"]
    J --> K["Attach session cookie"]
    G --> L["Send response"]
    I --> L
    K --> L
```

Una cookie ausente, un identificador mal formado o un registro ausente/expirado producen una sesión nueva y perezosa. El identificador entrante se valida antes de consultar el almacén. La primera escritura activa la sesión y genera su identificador.

**Que tu controlador solo lea no implica que la petición no cree una sesión.** La protección CSRF puede guardar su token y el seguimiento de navegación puede escribir la URL. Las rutas API no restauran ni guardan sesiones automáticamente; utiliza el contexto WEB para los ejemplos de esta sección.

## Expiración y renovación

Al persistir una sesión, Orionis establece su expiración en `ahora + lifetime`. Si `expire_on_close=False`, la cookie recibe `Max-Age=lifetime * 60`. Si es `True`, omite `Max-Age`; el plazo del registro en el servidor sigue existiendo y cerrar el navegador no ejecuta una eliminación inmediata en el almacén.

Una cookie de sesión puede restaurarse cuando el navegador recupera su sesión anterior; cerrar una ventana no es una operación fiable de logout. Consulta [Set-Cookie en MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie).

Con `renewal_interval=0` se guarda y se renueva la cookie en cada respuesta de una sesión activa. Con un intervalo positivo, una sesión restaurada que solo contiene escalares inmutables puede conservar su vencimiento y omitir la escritura y el `Set-Cookie` hasta que corresponda renovarla. El límite se comprueba cuando la respuesta está lista.

Las sesiones nuevas, las modificaciones, el envejecimiento de datos flash y las solicitudes de rotación siguen persistiendo. También se guardan de forma conservadora los payloads con listas, diccionarios u otros valores no escalares, porque pueden cambiar mediante una referencia sin activar `dirty`. Leer una sesión sigue consultando su almacén; el intervalo reduce renovaciones, no elimina las lecturas.

El seguimiento de una URL diferente también modifica datos. Por eso el intervalo es una optimización para sesiones sin cambios, no una promesa de que todas las peticiones esperen ese número de segundos antes de guardar.

## Rotar o invalidar desde un controlador

`regenerate()` solicita un nuevo identificador **conservando los datos**. El cambio no es inmediato: el gestor elimina el registro anterior, asigna otro ID y persiste al procesar la respuesta. Evita usar el valor de `Session.id` dentro del controlador como si ya fuera el identificador rotado.

`invalidate()` vacía los datos y solicita eliminar el registro y expirar la cookie. `clear()` solo vacía los valores; conserva el identificador de sesión y no equivale a una invalidación.

### Comparar las cuatro operaciones

| Operación | Datos | Identificador y registro | CSRF |
| --- | --- | --- | --- |
| Renovar por guardado | Se conservan. | Mismo ID; se mueve el vencimiento cuando corresponde persistir. | Se conserva. |
| `regenerate()` | Se conservan, incluidos valores internos. | Solicita borrar el ID anterior y guardar otro al procesar la respuesta. | Se conserva salvo que otro código lo sustituya. |
| `clear()` | Se vacían todos, también los internos. | No solicita revocación; conserva el ID. | Se elimina de los datos y se crea otro en una petición WEB posterior. |
| `invalidate()` | Se vacían. | Solicita borrar el registro y expirar la cookie. | Se elimina; una sesión posterior tiene otro token. |

La rotación realiza operaciones separadas de borrado y persistencia: no es una transacción atómica entre los dos IDs. La [guía de concurrencia](/es/sessions/stores-and-concurrency) explica las respuestas simultáneas y por qué una petición tardía no debe resucitar un registro revocado.

### Crear un controlador de demostración

Realiza este ejercicio como invitado en la aplicación local, sin una cuenta autenticada. Crea `app/http/controllers/session_lifecycle_controller.py`. El estado se recibe mediante `ISession` en `status` y mediante la fachada `Session` en las otras acciones: ambos acceden al mismo objeto de la petición. Solo se devuelve un valor permitido, no el payload completo ni el identificador.

```python
from orionis.http import JSONResponse, Request, response
from orionis.session.contracts import ISession
from orionis.support.facades import Session


class SessionLifecycleController:
    """Demonstrate session changes without exposing session identifiers."""

    async def status(self, request: Request, session: ISession) -> JSONResponse:
        """
        Return the demonstration value and the current request's CSRF proof.

        Parameters
        ----------
        request : Request
            WEB request prepared by the session and CSRF middleware.
        session : ISession
            State bound to this request by the framework.

        Returns
        -------
        JSONResponse
            Allowlisted state and a CSRF proof for the next same-origin POST.
        """
        return response.json(
            {
                "theme": session.get("lifecycle_theme"),
                "csrf": request.csrfToken(),
                "rotation_pending": session.wantsRegenerate,
                "invalidated": session.invalidated,
            },
            headers={"Cache-Control": "no-store, private"},
        )

    async def remember(self) -> JSONResponse:
        """
        Store the theme used to observe persistence across requests.

        Returns
        -------
        JSONResponse
            Receipt for a change saved by the session middleware.
        """
        Session.put("lifecycle_theme", "dark")
        return response.json({"message": "Theme saved."})

    async def rotate(self) -> JSONResponse:
        """
        Request a new identifier while retaining the current session data.

        Returns
        -------
        JSONResponse
            Pending rotation flag and the retained demonstration value.
        """
        Session.regenerate()
        return response.json({
            "rotation_pending": Session.wantsRegenerate,
            "theme": Session.get("lifecycle_theme"),
        })

    async def clear(self) -> JSONResponse:
        """
        Clear data without requesting identifier revocation.

        Returns
        -------
        JSONResponse
            Empty demonstration value and the false invalidation flag.
        """
        Session.clear()
        return response.json({
            "theme": Session.get("lifecycle_theme"),
            "invalidated": Session.invalidated,
        })

    async def invalidate(self) -> JSONResponse:
        """
        Request record deletion and cookie expiration for this guest session.

        Returns
        -------
        JSONResponse
            Invalidation flag before middleware deletes the record.
        """
        Session.invalidate()
        return response.json({"invalidated": Session.invalidated})
```

Añade las rutas siguientes al `routes/web.py` ya registrado en `bootstrap/app.py`. No las marques `.public` y no las muevas a `routes/api.py`: necesitan sesión y CSRF automáticos.

```python
from app.http.controllers.session_lifecycle_controller import (
    SessionLifecycleController,
)
from orionis.support.facades import Route


Route.group(prefix="/sessions/lifecycle", routes=[
    Route.get("/status", [SessionLifecycleController, "status"]),
    Route.post("/remember", [SessionLifecycleController, "remember"]),
    Route.post("/rotate", [SessionLifecycleController, "rotate"]),
    Route.post("/clear", [SessionLifecycleController, "clear"]),
    Route.post("/invalidate", [SessionLifecycleController, "invalidate"]),
])
```

Comprueba que `uv run orionis route:list` muestra las cinco rutas bajo `/sessions/lifecycle`. En el servidor y origen actuales, abre opcionalmente `/sessions/lifecycle/status`: debe devolver `200`, `theme: null` y un token `csrf`. El navegador conserva la cookie HttpOnly aunque no puedas leerla con `document.cookie`. Ese token de demostración se entrega con `Cache-Control: no-store, private` para las peticiones del mismo cliente; no registres su contenido.

### Probar el ciclo con un cliente que conserve cookies

Crea `app/console/commands/docs_try_session_lifecycle_command.py`. Utiliza la receta HTTP local con cookie `orionis_session_demo`, compartida con la introducción; si cambias el puerto, ajusta `BASE_URL`. El cliente mantiene los secretos en memoria e imprime comparaciones, no sus valores:

```python
"""Verify the local session lifecycle without printing cookies or CSRF values."""

from http import HTTPStatus

from http.cookiejar import CookieJar
import json
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, OpenerDirector, Request, build_opener
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication
from types import SimpleNamespace
from typing import ClassVar
from orionis.console import Argument
from asyncio import to_thread


BASE_URL = "http://127.0.0.1:8000"


def send(
    client: OpenerDirector,
    action: str,
    *,
    method: str = "GET",
    csrf: str | None = None,
) -> tuple[int, dict[str, object]]:
    """Send a lifecycle request and decode its JSON response.

    Parameters
    ----------
    client : OpenerDirector
        Client retaining the demonstration session cookie.
    action : str
        Lifecycle action below the configured application URL.
    method : str, optional
        HTTP method to send.
    csrf : str or None, optional
        Proof obtained through the same client's status request.

    Returns
    -------
    tuple[int, dict[str, object]]
        HTTP status and the decoded response, including expected errors.
    """
    headers = {"Accept": "application/json"}
    if csrf is not None:
        headers["X-CSRF-Token"] = csrf
    # Open only requests below the configured fixed HTTP(S) application origin.
    request = Request(  # noqa: S310
        BASE_URL + "/sessions/lifecycle/" + action,
        data=b"" if method == "POST" else None,
        headers=headers,
        method=method,
    )
    try:
        result = client.open(request, timeout=15)
    except HTTPError as error:
        result = error
    with result:
        return result.status, json.loads(result.read())


def proof(client: OpenerDirector) -> str:
    """Read a CSRF proof from the client's current session.

    Parameters
    ----------
    client : OpenerDirector
        Client retaining the cookie belonging to the requested proof.

    Returns
    -------
    str
        CSRF proof for a subsequent lifecycle POST.

    Raises
    ------
    RuntimeError
        If the status endpoint does not return a usable proof.
    """
    status, snapshot = send(client, "status")
    token = snapshot.get("csrf")
    if status != HTTPStatus.OK or not isinstance(token, str):
        message = "The WEB status route did not provide a CSRF proof."
        raise RuntimeError(message)
    return token


def identifier(jar: CookieJar, cookie_name: str) -> str | None:
    """Read the local recipe's session identifier for private comparisons.

    Parameters
    ----------
    jar : CookieJar
        Cookie jar used by this local demonstration.
    cookie_name : str
        Name configured through SESSION_COOKIE in the application.

    Returns
    -------
    str or None
        Session identifier retained only in client memory.
    """
    return next((cookie.value for cookie in jar if cookie.name == cookie_name), None)


def main(options: SimpleNamespace) -> None:
    """Compare persistence, rotation, clearing and invalidation on a local server.

    Parameters
    ----------
    options : SimpleNamespace
        Values parsed by the native application command.

    Returns
    -------
    None
        Print statuses and comparisons without exposing credential values.
    """
    cookie_name = options.cookie_name
    jar = CookieJar()
    client = build_opener(HTTPCookieProcessor(jar))
    csrf = proof(client)
    # Print only synthetic demonstration results through the CLI output stream.
    print("Without CSRF:", send(client, "remember", method="POST")[0])  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("Remember:", send(client, "remember", method="POST", csrf=csrf)[0])  # noqa: T201
    before_rotation = identifier(jar, cookie_name)
    # Print only synthetic demonstration results through the CLI output stream.
    print("Rotate:", send(client, "rotate", method="POST", csrf=csrf)[0])  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("Identifier changed:", identifier(jar, cookie_name) != before_rotation)  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("CSRF retained:", proof(client) == csrf)  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("Theme retained:", send(client, "status")[1]["theme"] == "dark")  # noqa: T201
    before_clear = identifier(jar, cookie_name)
    # Print only synthetic demonstration results through the CLI output stream.
    print("Clear:", send(client, "clear", method="POST", csrf=csrf)[0])  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("Identifier retained:", identifier(jar, cookie_name) == before_clear)  # noqa: T201
    csrf = proof(client)
    # Print only synthetic demonstration results through the CLI output stream.
    print("Theme cleared:", send(client, "status")[1]["theme"] is None)  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("Invalidate:", send(client, "invalidate", method="POST", csrf=csrf)[0])  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print("Cookie removed:", identifier(jar, cookie_name) is None)  # noqa: T201
    proof(client)
    # Print only synthetic demonstration results through the CLI output stream.
    print("New session:", identifier(jar, cookie_name) not in (None, before_clear))  # noqa: T201


class DocsTrySessionLifecycleCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-session-lifecycle"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="--cookie-name", default=None),
    ]

    async def handle(self, app: IApplication) -> int:
        """Run the example inside the current application runtime.

        Parameters
        ----------
        app : IApplication
            Application supplying the effective session cookie name.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        options = SimpleNamespace(
            cookie_name=self.getArgument("cookie_name")
            or str(app.config("session.cookie")),
        )
        await to_thread(main, options)
        return 0
```

En otra terminal, con el servidor todavía abierto:

```bash
uv run orionis docs:try-session-lifecycle
```

Si tu aplicación usa otro nombre, pasa `--cookie-name` con el valor de `SESSION_COOKIE`, por ejemplo `uv run orionis docs:try-session-lifecycle --cookie-name sessionid`. El nombre debe coincidir con la configuración; no es el identificador secreto.

Resultados esperados:

```text
Without CSRF: 419
Remember: 200
Rotate: 200
Identifier changed: True
CSRF retained: True
Theme retained: True
Clear: 200
Identifier retained: True
Theme cleared: True
Invalidate: 200
Cookie removed: True
New session: True
```

Después de `clear`, el cliente consulta `status` para obtener un CSRF nuevo antes de invalidar. Reutilizar el token borrado haría fallar el siguiente POST con `419`. La respuesta de `rotate` aún dice `rotation_pending: true` porque se construyó antes del guardado; la cookie de esa misma respuesta ya contiene el ID nuevo. La respuesta de `invalidate` expira la cookie; la consulta posterior crea otra sesión.

### Distinguir sesión de estado autenticado

Usa `await Auth.logout()` para [cerrar un acceso autenticado](/es/authentication/session-authentication). Coordina los datos de sesión, el contexto de identidad de la petición y la cookie «recordarme». `Session.clear()` y `Session.invalidate()` actúan sobre datos: una identidad que ya fue resuelta puede seguir en el contexto de esa petición y una credencial «recordarme» puede restaurar acceso más adelante. Para eliminar una preferencia sin tocar datos internos utiliza `forget("lifecycle_theme")`, no `clear()`.

El login nativo solicita la rotación y sustituye explícitamente CSRF; por eso un cliente debe obtener el token de nuevo después del login. El ejemplo de este ejercicio solo rota estado de invitado y conserva su CSRF. No construyas un login alternativo guardando `user_id` manualmente.

Llama a esta función desde una acción web autenticada.

```python
from orionis.session.contracts import ISession
from orionis.support.facades import Auth


async def sign_out(session: ISession):
    session.forget("draft")
    await Auth.logout()
```

### Respetar el límite de la respuesta y del contexto

- **API y `.public`:** no tienen sesión WEB automática. Arrancar `Application` no crea un binding `ISession`; inyectarlo o usar la fachada fuera de su scope produce un error. Registra la ruta como WEB cuando necesite cookies de sesión.
- **Streaming y SSE:** guarda o cambia el estado antes de devolver la respuesta del controlador. El middleware persiste y fija cookies antes de iterar el cuerpo; cambiar la sesión dentro de un generador de streaming llega tarde y no ejecuta un segundo guardado. Tampoco puedes cambiar cabeceras una vez enviadas.
- **WebSocket:** su cadena de conexión no ejecuta el middleware HTTP de sesiones. No presupongas `ISession`, renovación de cookie ni un guardado por cada mensaje. Sigue el [perfil WebSocket](/es/realtime) y diseña su autenticación explícitamente.
- **Tareas en segundo plano:** no captures la fachada ni el objeto de una petición para usarlo después. El binding se cierra con la operación; pasa únicamente los datos de aplicación necesarios a un servicio independiente.

## Fallos y precauciones de uso

- No construyas una sesión nueva en cada controlador ni compartas una instancia entre peticiones. Usa [la fachada o la inyección de `ISession`](/es/sessions/state-and-flash).
- El middleware es responsable de `SessionManager.start()`, `save()` y `abort()`, que son operaciones asíncronas de infraestructura. Las operaciones de datos del controlador son síncronas; no guardes manualmente una segunda vez.
- Una excepción del controlador que se transforma en respuesta todavía puede persistir datos flash y cambios de sesión. Si la petición no puede producir respuesta o se cancela, `abort()` elimina los IDs marcados para invalidación o reemplazo sin emitir una cookie nueva.
- Un registro restaurado que otra petición haya revocado no se vuelve a crear mediante una actualización tardía. Consulta [concurrencia](/es/sessions/stores-and-concurrency) para el alcance de esa protección.
- La cookie transporta el identificador, no el payload completo. Los almacenes de sesiones no cifran automáticamente cada payload; limita los datos guardados a los necesarios.
- `HttpOnly` protege la lectura de la cookie desde scripts y no reemplaza la protección CSRF. La cookie de sesión y la cookie opcional `XSRF-TOKEN` tienen propósitos distintos.

Si la sesión no se conserva entre peticiones, revisa el encabezado `Set-Cookie`, el envío posterior de la cookie, su dominio/ruta, `Secure` y el driver seleccionado. Si una petición WEB de escritura falla por CSRF, utiliza el token de la misma sesión. Los errores reales del backend se propagan; no se ocultan emitiendo una cookie que prometa datos que no se pudieron guardar.

Prueba el ciclo del adaptador fuera del middleware automático de sesiones.

```python
from orionis.session.manager import SessionManager
from orionis.http import Request, JSONResponse


async def test_session(manager: SessionManager, request: Request):
    session = await manager.start(request)
    try:
        session.put("step", 1)
        response = JSONResponse({"step": 1})
        await manager.save(response, session)
        return response
    except Exception:
        await manager.abort(session)
        raise
```

### Inspeccionar cambios pendientes del ciclo de vida

`session.isNew`, `session.invalidated` y `session.wantsRegenerate` son propiedades booleanas síncronas. Distinguen una sesión aún no persistida con su identificador actual, una invalidación solicitada y una rotación de identificador solicitada. `regenerate()` e `invalidate()` programan trabajo de almacenamiento para el middleware; consultar estas propiedades no persiste nada. Utilízalas para integrar comportamiento propio de respuesta y deja el guardado y las cookies a la capa de sesión WEB.
