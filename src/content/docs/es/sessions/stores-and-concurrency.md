---
title: "Elegir almacenamiento y entender concurrencia"
description: "Configura los drivers memory, file, cache y database, conoce cómo persisten las sesiones y qué ocurre con la expiración y las peticiones simultáneas."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


El driver decide dónde guarda Orionis los datos de sesión. La cookie conserva únicamente el identificador: el payload permanece en el servidor. Cambiar de driver no modifica la API de `ISession` ni de la fachada `Session`.

Conserva el driver actual. Consulta estas alternativas solo si el proyecto necesita cambiar de almacenamiento; `config/session.py` y sus variables de entorno describen ese cambio deliberado, no requisitos para ejecutar el controlador.

| Driver | Persistencia y alcance | Uso habitual |
|---|---|---|
| `memory` | Una instancia del store dentro de un proceso; se pierde al reiniciar. | Desarrollo y pruebas con un solo proceso. |
| `file` | Archivos en el directorio configurado. | Conservar sesiones entre reinicios en un servidor con almacenamiento persistente. |
| `cache` | Repositorio de caché configurado. El alcance y la retención dependen del backend. | Reutiliza un almacén como Redis o Memcached. Con Inertia, consulta los [requisitos de las sesiones protegidas](#guarded-sessions). |
| `database` | Filas en una tabla de la conexión elegida. | Compartir sesiones entre procesos que consultan la misma base de datos. |

Integra el ejemplo en tu [aplicación actual](/es/sessions#session-demo), conservando su entorno, `APP_KEY`, almacén y archivo WEB ya registrado. Solo guarda preferencias anónimas: no necesita usuarios, login ni tablas de autenticación. Las variables de las recetas describen cambios deliberados; no reemplaces el entorno para probar el controlador. Tras un cambio real de configuración, recarga los procesos mediante el flujo normal del proyecto.

Usa el controlador con el almacenamiento actual. Consulta las recetas solo si el proyecto necesita cambiar de backend; ese cambio requiere planificación y no migra las sesiones existentes. La comprobación de dos procesos del final es un diagnóstico opcional, no un paso previo para utilizar sesiones.

## Usar datos que puedan persistirse en cualquier driver

Este controlador se integra en las rutas WEB actuales y utiliza el store que ya está configurado. No cambies de driver, base de datos ni proceso para copiarlo; las recetas posteriores son una referencia de arquitectura, no pasos previos.

La lógica del controlador sigue siendo la misma con cualquiera de los cuatro drivers. Por ejemplo, en `app/http/controllers/display_preferences_controller.py`:

```python
import os
from orionis.http import JSONResponse, Request
from orionis.session.contracts.session import ISession


class DisplayPreferencesController:
    """Demonstrate persistent preferences across local server processes."""

    async def compact(self, session: ISession) -> JSONResponse:
        """Store compact preferences in the current request's session.

        Parameters
        ----------
        session : ISession
            Session supplied by the WEB middleware.

        Returns
        -------
        JSONResponse
            Saved preferences and the process handling this request.
        """
        session.put("display", {
            "layout": "compact",
            "page_size": 20,
            "show_help": True,
        })
        return JSONResponse({
            "display": session.get("display"), "worker_pid": os.getpid(),
        })

    async def show(self, session: ISession) -> JSONResponse:
        """Read preferences without assuming that another process stored them.

        Parameters
        ----------
        session : ISession
            Session restored for this request, or new state on a miss.

        Returns
        -------
        JSONResponse
            Stored preferences or the default comfortable layout.
        """
        return JSONResponse({
            "display": session.get("display", {"layout": "comfortable"}),
            "worker_pid": os.getpid(),
        })

    async def csrf(self, request: Request) -> JSONResponse:
        """Return the WEB session's proof for the local test client.

        Parameters
        ----------
        request : Request
            Request prepared by session and CSRF middleware.

        Returns
        -------
        JSONResponse
            CSRF proof without allowing response caching.
        """
        return JSONResponse(
            {"csrf": request.csrfToken()},
            headers={"Cache-Control": "no-store, private"},
        )
```

Registra estas acciones en `routes/web.py`, donde el middleware inicia y guarda la sesión:

```python
from app.http.controllers.display_preferences_controller import (
    DisplayPreferencesController,
)
from orionis.support.facades import Route


Route.put(
    "/sessions/storage/preferences", [DisplayPreferencesController, "compact"],
)
Route.get(
    "/sessions/storage/preferences", [DisplayPreferencesController, "show"],
)
Route.get("/sessions/storage/csrf", [DisplayPreferencesController, "csrf"])
```

Estas rutas son WEB y no llevan `.public`: necesitan el perfil de sesión y [CSRF](/es/sessions/configuration-and-security/). El `PUT` modifica estado y exige esa prueba; el `GET` lee las preferencias con la misma cookie. `/sessions/storage/csrf` permite iniciar la demostración sin login; mantenlo bajo la política de origen de la aplicación, sin un CORS permisivo para sitios ajenos. `worker_pid` es un diagnóstico local para identificar el proceso, no un identificador de sesión.

File y database serializan el payload como JSON mediante `msgspec`. El adaptador de sesión `cache` delega la serialización en su repositorio; los backends nativos construidos por `CacheManager` utilizan JSON. Con sesiones ordinarias, comprueba el contrato y el serializador del backend personalizado. Las sesiones protegidas también requieren comparación atómica. Para mantener datos portables, guarda cadenas, números, booleanos, `None`, listas y diccionarios con claves de texto. Una fecha puede volver como cadena y una tupla como lista; transforma esos valores explícitamente si necesitas reconstruir sus tipos.

El store `memory` copia los registros y puede conservar objetos que no tienen el mismo comportamiento al serializarse. Evita guardar modelos ORM, conexiones, peticiones u otros objetos vivos suponiendo que funcionarán igual al cambiar de driver.

## Memory: comenzar sin servicios adicionales

Los bloques de entorno siguientes son referencias para cambios deliberados del componente, no requisitos de estos ejercicios. Conserva la configuración efectiva actual; no copies un bloque encima del entorno ni cambies la base predeterminada, las sesiones o la política de autenticación para reproducir una muestra.

```dotenv
SESSION_DRIVER=memory
```

Es el respaldo de configuración del core, no una instrucción para cambiar el almacenamiento actual. `memory` no necesita archivos de sesión, Redis ni una tabla de base de datos.

Cada instancia mantiene su propio diccionario. Dos workers no comparten datos ni revocaciones, aunque pertenezcan a la misma aplicación. Reiniciar el proceso elimina las sesiones que almacenaba; el navegador puede conservar una cookie cuyo registro ya no existe.

Este store está pensado para el modelo habitual de un bucle asíncrono; no ofrece una garantía general de acceso seguro desde varios hilos.

Elige un almacenamiento compartido cuando las peticiones de un usuario puedan llegar a distintos procesos o servidores.

## File: persistir en el sistema de archivos

```dotenv
SESSION_DRIVER=file
SESSION_FILES=storage/framework/sessions
```

Una ruta relativa se resuelve desde la raíz del proyecto. Orionis crea el directorio si no existe y guarda un archivo `<identificador>.json` por sesión, con sus datos y su fecha de expiración. El archivo representa el vencimiento en UTC.

La cuenta que ejecuta la aplicación necesita permisos para crear, leer, reemplazar y eliminar archivos en ese directorio. Si el despliegue usa contenedores, el directorio debe conservarse entre reemplazos para mantener esas sesiones.

El store ejecuta el I/O en hilos de trabajo y publica cada escritura mediante un archivo temporal y un reemplazo atómico. Sus locks coordinan la lectura, actualización y eliminación entre procesos que acceden al mismo directorio. Esto protege cada operación de almacenamiento; no bloquea todo el procesamiento de una petición.

Varios procesos de un mismo servidor pueden utilizar el mismo directorio. En servidores diferentes, una ruta con el mismo nombre no comparte los archivos: necesitan un volumen común cuya semántica de locks y reemplazos sea apropiada, o un backend de red como Redis o una base de datos.

## Cache: utilizar un repositorio de caché

`SESSION_DRIVER=cache` selecciona el adaptador de sesiones; `SESSION_CACHE_STORE` selecciona el repositorio de caché que utiliza. Para una receta compartida entre procesos del mismo equipo **sin Redis**, utiliza archivos de caché:

```dotenv
SESSION_DRIVER=cache
SESSION_CACHE_STORE=file
CACHE_FILE_PATH=storage/framework/session-cache
CACHE_PREFIX=session_tutorial
```

Orionis crea el directorio y utiliza su backend de caché de archivos. Es distinto del driver de sesión `file`: este guarda registros de sesión directamente en `SESSION_FILES`, mientras que `cache` envuelve cada registro como entrada de caché y aplica su TTL. `CACHE_FILE_PATH`, el prefijo y el directorio físico deben coincidir en ambos procesos. Una ruta igual en máquinas distintas sigue siendo almacenamiento separado.

No necesitas migraciones SQL con esta receta. `CACHE_FILE_PATH` también cambia el directorio de cualquier otro uso de `Cache.store("file")` en la aplicación; no crea un repositorio con nombre independiente. `Cache.clear()` vacía el backend, no únicamente las claves del prefijo, por lo que debes coordinar su uso si hay sesiones en él. Elegir `SESSION_CACHE_STORE=memory` vuelve a limitar los datos a cada proceso.

Para Redis, sustituye esa receta por:

```dotenv
SESSION_DRIVER=cache
SESSION_CACHE_STORE=redis

REDIS_HOST=127.0.0.1
REDIS_PORT=int:6379
REDIS_DB=int:0
```

Este ejemplo usa la configuración Redis de `config/cache.py` y necesita un servidor Redis accesible en esa dirección. Si requiere autenticación, configura también `REDIS_PASSWORD`.

El store de sesión no cifra el payload: sus archivos, la columna SQL y el valor de caché contienen los datos serializados. No existe un ajuste `SESSION_ENCRYPT`. `REDIS_PASSWORD` autentica el acceso a Redis; no cifra por sí solo los datos ni el transporte. La entidad Redis integrada expone host, puerto, base y contraseña, sin una opción TLS propia. Configura la protección del servicio y del almacenamiento en tu despliegue y guarda en sesión únicamente lo necesario. Las opciones `Secure` y `HttpOnly` de la cookie tampoco cifran el payload del servidor.

Los nombres nativos de repositorio son `memory`, `file`, `redis`, `memcached` y `database`. Su configuración y requisitos pertenecen al [sistema de caché](/es/cache/stores-and-drivers/). Si no defines `SESSION_CACHE_STORE`, se utiliza el repositorio predeterminado de caché, seleccionado con `CACHE_STORE` en la configuración del proyecto.

Si activas rutas de página Inertia, el driver `cache` exige un `CacheRepository` con uno de estos cinco backends admitidos. Si un adaptador personalizado solo expone los mismos métodos, Orionis lanza `SessionStorageException` al preparar la entrega de páginas durante el arranque HTTP. Selecciona un almacén de caché admitido o un driver directo de sesión como `file` o `database`.

El store guarda cada sesión bajo `session:<identificador>` y aplica también `CACHE_PREFIX` cuando está configurado. El payload representa el vencimiento en UTC y el TTL se calcula en segundos completos a partir del tiempo restante. Al actualizar una sesión existente utiliza el reemplazo condicional de la caché, no una creación incondicional de la clave.

Al truncar el TTL, una sesión de caché puede dejar de estar disponible hasta un segundo antes de su plazo. Una escritura con menos de un segundo restante elimina su clave; una actualización con ese plazo devuelve `False`. No se envía TTL cero como si significara una sesión permanente.

El alcance depende del repositorio: `cache` con `SESSION_CACHE_STORE=memory` sigue siendo local al proceso; seleccionar `cache` por sí solo no convierte las sesiones en compartidas. Borrar las entradas de ese repositorio, incluidas las sesiones, hará que los clientes afectados comiencen una sesión nueva.

```python
from orionis.cache.contracts import ICacheManager


def session_store(cache: ICacheManager):
    return cache.store("file")
```

Usa un backend desechable para esta prueba. No vacíes el almacén de sesiones activo.

```python
from orionis.cache import CacheRepository
from orionis.cache.stores.memory import build


async def clear_fixture():
    cache = CacheRepository(build())
    await cache.set("sample", 1)
    await cache.clear()
    return await cache.has("sample")
```

<a id="sql-session-store"></a>

## Database: compartir sesiones mediante una tabla

Para usar la conexión SQLite definida en `config/database.py`:

```dotenv
SESSION_DRIVER=database
SESSION_DB_CONNECTION=sqlite
SESSION_DB_TABLE=sessions

```

`SESSION_DB_CONNECTION` es el nombre de una conexión configurada, no una URL ni un nombre de driver independiente. Si no lo defines, el manager utiliza la conexión predeterminada de base de datos. `SESSION_DB_TABLE` vale `sessions` de forma predeterminada; se aplica el prefijo configurado en la conexión.

El store utiliza esta estructura:

| Columna | Contenido |
|---|---|
| `id` | Cadena de hasta 255 caracteres; clave primaria del identificador de sesión. |
| `payload` | Texto JSON con los datos de sesión. |
| `expires_at` | Entero con la expiración como segundos Unix. |

La tabla se comprueba y se crea, si falta, en la primera operación del store. La conexión debe estar disponible y disponer de los permisos necesarios para esa creación cuando corresponda. Una tabla existente debe respetar la estructura esperada; el store no transforma un esquema incompatible.

Prepara la tabla SQL antes de recibir peticiones mediante [`session:migrate`](/es/database/commands#session-migrate):

```bash
uv run orionis session:migrate
```

El comando lee `SESSION_DB_CONNECTION` y `SESSION_DB_TABLE`, respeta el prefijo SQL y crea la tabla faltante desde la definición del framework aunque `SESSION_DRIVER` seleccione otro store. No admite `--database`, conserva las sesiones existentes al repetirlo y no ejecuta migraciones de aplicación ni escribe en su historial. No traslada datos ni modifica tablas incompatibles; consulta [proyectos existentes](/es/database/migrations#framework-storage-tables).

Para el ejemplo SQLite, la carpeta `database/` del proyecto debe existir; la conexión creará el archivo si falta. No uses `:memory:` para compartir sesiones: cada proceso tendría su propia base temporal. `session:migrate` no necesita un modelo ORM ni una migración manual para `sessions`; una ejecución correcta imprime `Session table migrated successfully.`. Al completar la prueba HTTP de abajo habrá una fila con el ID opaco en `id`, el diccionario serializado en `payload` y un número de segundos Unix en `expires_at`. No copies esos IDs a logs ni los elijas desde el cliente.

Puedes repetir `uv run orionis session:migrate` sin vaciar las filas. Para usar PostgreSQL, MySQL u otra conexión admitida, prepara su configuración y cambia `SESSION_DB_CONNECTION` a su nombre; no inventes una conexión escribiendo solamente el driver. La receta SQLite es local: cambiar `DB_CONNECTION` también cambia la conexión predeterminada del resto de la aplicación.

El driver exige una conexión con restricciones de unicidad efectivas. La implementación rechaza Redshift para sesiones, porque no proporciona la garantía requerida de una sola fila por identificador.

## Peticiones simultáneas y revocación

Orionis diferencia entre crear una sesión nueva y actualizar una existente. Si otra petición elimina o expira el registro antes de guardarlo, la actualización condicional falla y la petición atrasada no lo vuelve a crear. La rotación de identificador elimina primero el registro anterior.

La garantía afecta al registro persistido: no cancela un controlador que ya se está ejecutando ni revierte acciones de negocio que haya realizado. Esas operaciones necesitan sus propios controles de autorización y concurrencia.

Con el gestor de sesión ordinario, dos peticiones pueden sobrescribir los cambios de la otra en una sesión vigente.

1. Dos peticiones cargan el mismo carrito de sesión.
2. Cada una añade un producto a su copia.
3. Ambas guardan el payload completo.
4. La última escritura aceptada puede reemplazar los cambios de la otra.

Los locks de archivo y las actualizaciones condicionales de database/cache protegen sus operaciones de almacenamiento; no constituyen una transacción sobre todo el controlador. Para cantidades que deban actualizarse sin pérdida, utiliza datos de dominio y su control de concurrencia, por ejemplo una [transacción de base de datos](/es/database/transactions/).

La actualización condicional ordinaria comprueba que el ID existe y sigue vigente. No compara los datos con el estado original. Leer `get("count")` y después ejecutar `put("count", count + 1)` no garantiza un incremento atómico, incluso con Redis.

Si la actualización de una sesión restaurada falla porque el registro fue eliminado o venció, el manager invalida el estado de esa petición y no publica otra cookie de sesión. Durante una rotación de una sesión restaurada, si ya no puede eliminar el ID anterior, tampoco crea el sucesor. Esta protección usa `update` para sesiones existentes; llamar manualmente a `write()` es una operación distinta y no debe utilizarse para eludirla. El controlador de aplicación solo trabaja con `ISession`; el middleware se encarga de guardar.

<a id="guarded-sessions"></a>

### Sesiones protegidas con Inertia

Activar [páginas Inertia](/es/inertia/configuration) protege también el middleware de sesión web compartido. Al guardar cambios, Orionis compara el registro persistido con el que cargó la petición. Si dos escrituras parten del mismo registro, la primera puede completarse y la segunda recibir **409 Conflict**. Si se revocó el ID, la escritura obsoleta recibe **401 Unauthorized**. Una respuesta de navegación con `409` y `X-Inertia-Location` tiene otro significado. Consulta la [guía de pruebas de Inertia](/es/inertia/testing) para distinguir estos casos.

Un fallo al guardar la sesión no revierte un pago o una escritura en la base de datos que haya realizado el controlador. Antes de repetir una operación, comprueba el usuario actual y el estado de los datos de negocio.

## Expiración, limpieza y cambios de backend

`SESSION_LIFETIME` determina la vigencia de la sesión en minutos. La [configuración de renovación](/es/sessions/configuration-and-security/) controla cuándo se vuelve a guardar un payload sin cambios y cuándo se renueva la cookie.

Un registro vencido deja de ser válido aunque todavía exista físicamente. Memory, file y database rechazan los registros expirados al leerlos; file también descarta archivos corruptos. Cache comprueba la expiración y utiliza el TTL del repositorio, cuya eliminación física depende del backend.

El contrato `ISessionStore` de `orionis.session.contracts` utiliza métodos asíncronos. `read(session_id)` devuelve un `SessionRecord` o `None`. `write(record)` crea o sobrescribe una entrada, `update(record)` actualiza condicionalmente una entrada vigente y devuelve un booleano, y `delete(session_id)` indica si se eliminó una entrada. Cada registro contiene `id`, `data` y `expires_at`. `expires_at` devuelve la fecha de vencimiento con la zona de `config/app.py`. Por ejemplo, el instante `2026-11-24T02:00:00Z` se presenta como `2026-11-23T21:00:00-05:00` en `America/Bogota`. La renovación, el TTL y la recolección comparan instantes y plazos: un cambio de offset por horario de verano no modifica el instante. Esto no promete un reloj monotónico ante ajustes del sistema; mantén coordinados los relojes de servidores y backends. `SessionManager` construye el backend seleccionado por la configuración del driver. Registrar `ISessionStore` en el contenedor no añade un driver.

Los stores proporcionan `gc()` para recolectar registros expirados; en cache es una operación vacía porque la expiración se delega al repositorio. El manager de sesiones no programa una recolección masiva automática. Si necesitas retirar archivos o filas expirados que ya no reciben lecturas, incorpora mantenimiento explícito del almacenamiento elegido.

Cambiar de driver, directorio, repositorio de caché, prefijo o tabla cambia el lugar donde Orionis busca las sesiones. No hay una migración automática de los registros anteriores. Planifica ese cambio teniendo en cuenta que las cookies existentes pueden dejar de encontrar su sesión.

Pasa un almacén aislado y una sesión creada por la prueba. La limpieza puede afectar a otras sesiones caducadas.

```python
from orionis.session.contracts import ISessionStore


async def exercise_store(store: ISessionStore, session_id: str):
    record = await store.read(session_id)
    if record is None:
        return False
    updated = await store.update(record)
    await store.delete(session_id)
    await store.gc()
    return updated
```

### Comprobar dos procesos con la misma cookie

**Diagnóstico multiproceso opcional.** No es un requisito para usar sesiones. Conserva el store y configuración actuales. Si tu despliegue ya tiene dos workers accesibles de forma controlada, úsalo; los puertos locales siguientes solo ilustran un diagnóstico autorizado cuando realmente necesitas dos procesos, no otro servidor obligatorio.

Desde la raíz del mismo proyecto, abre dos terminales. En la primera ejecuta:

```bash
uv run orionis serve --host 127.0.0.1 --port 8001 --no-reload
```

En la segunda:

```bash
uv run orionis serve --host 127.0.0.1 --port 8002 --no-reload
```

Son dos procesos independientes con la misma configuración, como dos workers respecto al alcance del almacenamiento. `serve` no ofrece un argumento `--workers`; usamos dos puertos para dirigir cada llamada a un proceso concreto. Un balanceador no garantiza alternancia entre workers. Conserva `127.0.0.1` en ambas URL: cambiarlo por `localhost` en una de ellas cambia el host de la cookie.

Crea `app/console/commands/docs_try_session_storage_command.py` y ejecútalo desde una tercera terminal. El cliente conserva la cookie en memoria, obtiene CSRF del primer proceso, escribe y lee allí, y después consulta al segundo. No imprime la cookie ni el token CSRF.

```python
"""Compare session persistence in two local Orionis processes."""

from http.cookiejar import CookieJar
import json
import sys
from typing import Any
from urllib.parse import urlsplit
from urllib.request import HTTPCookieProcessor, OpenerDirector, Request, build_opener
from orionis.console.base import BaseCommand
from types import SimpleNamespace
from typing import ClassVar
from orionis.console import Argument
from asyncio import to_thread


def read_json(
    client: OpenerDirector,
    base: str,
    path: str,
    *,
    method: str = "GET",
    csrf: str | None = None,
) -> dict[str, Any]:
    """Send a local WEB request using the client's current cookies.

    Parameters
    ----------
    client : OpenerDirector
        Client retaining cookies in memory between both server ports.
    base : str
        Base URL of the selected local process.
    path : str
        Route to call below that base URL.
    method : str, optional
        HTTP method for this request.
    csrf : str or None, optional
        Session proof required for the modifying request.

    Returns
    -------
    dict[str, Any]
        Decoded JSON response.

    Raises
    ------
    ValueError
        If the base URL is not an HTTP or HTTPS loopback address.
    """
    target = urlsplit(base)
    if target.scheme not in {"http", "https"} or target.hostname != "127.0.0.1":
        message = "Use http://127.0.0.1 or https://127.0.0.1 and a local server port."
        raise ValueError(message)
    headers = {"Accept": "application/json"}
    if csrf is not None:
        headers["X-CSRF-Token"] = csrf
    # Restrict the scheme and host above before opening the local request.
    request = Request(  # noqa: S310
        base.rstrip("/") + path,
        headers=headers,
        method=method,
    )
    with client.open(request, timeout=15) as result:
        return json.load(result)


def main(options: SimpleNamespace) -> None:
    """Write through one process and read through both processes.

    Parameters
    ----------
    options : SimpleNamespace
        Values parsed by the native application command.

    Returns
    -------
    None
        Print preferences and process identifiers without printing credentials.
    """
    args = options
    client = build_opener(HTTPCookieProcessor(CookieJar()))
    proof = read_json(client, args.first, "/sessions/storage/csrf")
    saved = read_json(
        client,
        args.first,
        "/sessions/storage/preferences",
        method="PUT",
        csrf=proof["csrf"],
    )
    first = read_json(client, args.first, "/sessions/storage/preferences")
    second = read_json(client, args.second, "/sessions/storage/preferences")
    for label, payload in (
        ("Saved", saved),
        ("First process", first),
        ("Second process", second),
    ):
        sys.stdout.write(f"{label}: {payload}\n")


class DocsTrySessionStorageCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-session-storage"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    arguments: ClassVar[list[Argument]] = [
        Argument(name_or_flags="--first", default="http://127.0.0.1:8001"),
        Argument(name_or_flags="--second", default="http://127.0.0.1:8002"),
    ]

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        options = SimpleNamespace(
            first=self.getArgument("first"),
            second=self.getArgument("second"),
        )
        await to_thread(main, options)
        return 0
```

Si la aplicación ya utiliza HTTPS, indica sus dos orígenes HTTPS de loopback mediante `--first` y `--second`; la biblioteca estándar verifica sus certificados con el almacén de confianza normal. Conserva las cookies Secure. Los comandos HTTP anteriores corresponden a una aplicación local cuya política actual ya permite HTTP.

```bash
uv run orionis docs:try-session-storage
```

`Saved` y `First process` deben mostrar `layout: compact` y el mismo PID; `Second process` debe tener otro PID. Con una sesión nueva y antes de su vencimiento:

| Receta seleccionada en ambos procesos | Layout leído por el segundo |
| --- | --- |
| `memory` | `comfortable`: no encuentra la sesión del primero. |
| `file`, mismo directorio físico | `compact`. |
| `cache` + `memory` | `comfortable`. |
| `cache` + `file`, mismo directorio y prefijo | `compact`. |
| `database`, misma tabla en el mismo archivo SQLite | `compact`. |

No cambies `.env` ni alternes el driver de una aplicación en uso para repetir el diagnóstico. Si estás evaluando una migración de almacenamiento autorizada, aplica su perfil de despliegue de forma controlada, prepara únicamente las tablas ausentes y recarga los procesos por su flujo habitual. Cada ejecución del cliente usa una cookie nueva y no necesita borrar registros existentes. Con `memory`, una cookie no comparte el diccionario del otro proceso.
