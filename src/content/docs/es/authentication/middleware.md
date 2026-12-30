---
title: "Middleware de autenticación y acceso"
description: "Resuelve identidades y exige sesión, token, permisos, roles o policies antes de ejecutar los controladores."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Los middleware de autenticación resuelven o exigen una identidad. Los de autorización comprueban si esa identidad puede realizar una operación. Se aplican antes del controlador y pueden terminar la petición con una redirección o una respuesta de error.

Importa las clases desde `orionis.auth.middleware` y registra clases, no instancias parametrizadas. La guía general de [middleware HTTP](/es/http/middleware) explica su creación, registro global y encadenamiento; esta página se concentra en los componentes de autenticación.

## Preparar los ejemplos

Aplica estos middleware a las rutas y grupos que tu aplicación ya tiene. Conserva su proveedor, modelo, login y origen; comprueba el acceso autenticado con una sesión o credencial válida de una cuenta propia. Las comprobaciones de invitado no necesitan iniciar sesión. Ada y el seeder de permisos del final son una matriz opcional para obtener resultados exactos, no requisitos del middleware.

Integra únicamente las piezas que necesites en los archivos actuales. La tabla distingue el código de aplicación de los datos opcionales de comprobación; no indica un orden obligatorio de creación:

| Archivo | Responsabilidad |
| --- | --- |
| `app/http/controllers/access_examples_controller.py` | Devolver el perfil, los reportes o la oferta para invitados. |
| `routes/web.py` | Registrar el perfil y la oferta dentro del flujo de navegador. |
| `database/seeders/s20261215000001_middleware_access.py` | Opcional: asignar permisos y roles a la cuenta sintética Ada si eliges su matriz de comprobación. |
| `app/http/middleware/can_read_reports.py` | Declarar qué permiso exige una ruta de reportes. |
| `routes/api.py` | Registrar el grupo PAT y, si habilitas JWT, su endpoint separado. |
| `app/http/middleware/editors_only.py` | Restringir una zona de navegador al rol `docs_middleware_editor`. |

Conserva los archivos WEB y API que ya registra `app.withRouting(...)` en tu bootstrap; añade un registro solo si falta el archivo necesario. Integra las rutas en sus archivos actuales. Como comprobación opcional, `uv run orionis route:list` muestra las URLs y métodos; pruébalos en el servidor y origen que ya utilizas, sin iniciar otra instancia. El nombre de un directorio no añade `/api` a las URLs.

En `bootstrap/app.py`, conserva los archivos de rutas existentes en el mismo registro. Completa la configuración antes de crear la aplicación.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```

## Resolver identidad y exigir autenticación

En las rutas WEB ordinarias, el kernel ejecuta `StartSessionMiddleware`, `CSRFTokenMiddleware` y `ResolveSessionIdentityMiddleware`. En las rutas API ordinarias selecciona `ResolveTokenIdentityMiddleware` o `ResolveJwtIdentityMiddleware` mediante `.authGuard("token" | "jwt")` o `auth.api_guard` (`AUTH_API_GUARD`, predeterminado `token`). El selector se configura al registrar la ruta; no es un argumento del cliente. Resolver identidad permite continuar a un invitado: una ruta no se vuelve privada por estar en `routes/web.py` o `routes/api.py`.

| Middleware | Qué hace |
| --- | --- |
| `ResolveIdentityMiddleware` | Usa el guard ya seleccionado o el predeterminado y continúa con identidad o invitado. |
| `ResolveSessionIdentityMiddleware` | Resuelve sesión y credencial «recordarme»; permite invitados. El kernel lo añade a WEB. |
| `ResolveTokenIdentityMiddleware` | Resuelve el token Bearer; permite invitados. El kernel lo añade a API cuando el guard seleccionado es `token`. |
| `ResolveJwtIdentityMiddleware` | Permite invitados sin Bearer; valida el access JWT presente y rechaza uno inválido con `401`. El kernel lo añade a API cuando el guard seleccionado es `jwt`. |
| `AuthenticateMiddleware` | Exige identidad reutilizando el guard del contexto o el predeterminado. |
| `AuthenticateSessionMiddleware` | Exige identidad del guard `session`. |
| `AuthenticateTokenMiddleware` | Exige identidad del guard `token`. |
| `AuthenticateJwtMiddleware` | Exige identidad del guard `jwt`; requiere el perfil JWT habilitado. |
| `GuestMiddleware` | Deja continuar a invitados de sesión y restringe las páginas de login/registro a ellos. |

No necesitas repetir los resolvers que el kernel ya aporta. Utiliza los middleware `Authenticate*` en las rutas privadas y `GuestMiddleware` en páginas que solo deben recibir invitados.

El contexto de identidad pertenece a la petición. Repetir la resolución con el mismo guard reutiliza ese resultado; una petición ya autenticada no puede sustituirlo por otro guard. Define cada endpoint en el contexto WEB o API adecuado y elige el middleware correspondiente. Una petición ya asignada a JWT no puede cambiar de guard, aunque sea invitada; tampoco puede cambiar hacia JWT desde otro guard resuelto. El kernel rechaza al arrancar los middlewares incompatibles con la selección JWT de la ruta.

Una ruta que permite invitados conserva el perfil WEB o API ordinario. `.public()` tiene otro significado: omite automáticamente sesión, CSRF y resolución de identidad, aunque mantiene los controles globales y los middlewares explícitos. No lo uses para eludir CSRF en endpoints que acepten cookies. `.public(enabled=False)` conserva el perfil ordinario dentro de un grupo público.

En `routes/api.py`, deja pública la comprobación de estado y selecciona el guard de token solo para la acción privada. Ambos controladores pertenecen a tu aplicación.

```python
Route.get("/api/status", status).public()
Route.get("/api/me", profile).authGuard("token")
```

### Separar tres preguntas de acceso

Para `GET /api/reports`, el flujo será:

1. **Resolver:** el kernel selecciona PAT y busca al propietario del Bearer. Sin credencial válida, PAT deja el contexto como invitado.
2. **Autenticar:** `AuthenticateTokenMiddleware` exige una identidad; un invitado recibe `401` y el controlador no se ejecuta.
3. **Autorizar:** `CanReadReports` exige el permiso efectivo `reports.read`; una identidad que no puede leer reportes recibe `403`.
4. **Responder:** solo después se llama al método `reports` del controlador y se devuelve `200`.

Una ruta de estado que admita invitados puede necesitar únicamente el primer paso. Una ruta privada necesita el segundo. Una operación restringida, como leer reportes internos, necesita además el tercero. No añadas todos los resolvers a una misma ruta: selecciona el mecanismo que va a utilizar.

## Proteger una ruta de navegador

Crea `app/http/controllers/access_examples_controller.py`. Sus acciones se reutilizarán en los siguientes ejemplos:

Estas concesiones modifican deliberadamente la cuenta creada en el [tutorial de sesión](/es/authentication/session-authentication#local-account). Confirma que es tu cuenta de ejercicio antes de ejecutar el seeder; si no, cambia la dirección de forma coherente. Esta guía tiene roles propios y rechaza una reserva ya existente, por lo que no amplía el rol de otra guía.

```python
from orionis.http import JSONResponse, Response, response
from orionis.support.facades import Auth


class AccessExamplesController:
    """Serve responses for the protected middleware examples."""

    async def profile(self) -> JSONResponse:
        """
        Return the identifier bound to the current request.

        Returns
        -------
        JSONResponse
            Authenticated request identifier.
        """
        return response.json({"user_id": Auth.identifier()})

    async def reports(self) -> JSONResponse:
        """
        Return the reports protected by route middleware.

        Returns
        -------
        JSONResponse
            Reports returned after access checks succeed.
        """
        return response.json({"reports": ["Monthly report"]})

    async def guestOffer(self) -> Response:
        """
        Return the offer restricted to session guests.

        Returns
        -------
        Response
            Text inviting the guest to create an account or sign in.
        """
        return response.text("Create an account or sign in.")
```

En `routes/web.py`:

```python
from app.http.controllers.access_examples_controller import AccessExamplesController
from orionis.auth.middleware import AuthenticateSessionMiddleware, GuestMiddleware
from orionis.support.facades import Route

Route.get(
    "/account/profile",
    [AccessExamplesController, "profile"],
).middleware(AuthenticateSessionMiddleware)

Route.get(
    "/guest-offer",
    [AccessExamplesController, "guestOffer"],
).middleware(GuestMiddleware)
```

Con sesión autenticada, `GET /account/profile` devuelve el identificador de esa petición. Un invitado que navega normalmente recibe `302` hacia `auth.session.redirect_to`, configurado como `/login` en el archivo del proyecto. Un cliente que pide JSON o envía una petición AJAX recibe `401`. Si `redirect_to` es `None`, el navegador también recibe `401`.

`GuestMiddleware` permite consultar `/guest-offer` como invitado. Para un usuario autenticado de navegador redirige a `auth.session.home`; para JSON/AJAX produce `403`. Una subclase puede establecer `redirect_to` para utilizar un destino propio.

Las **[páginas compiladas de Inertia](/es/inertia/forms)** usan las redirecciones de navegador tanto para el documento inicial como para las visitas posteriores de Inertia. Con `auth.session.redirect_to="/login"`, un invitado que pide JSON a la ruta de perfil anterior recibe `401`. Si la misma sesión vence en una página protegida de Inertia, la siguiente visita redirige a `/login` incluso por XHR. En una página de Inertia reservada a invitados, el usuario autenticado sigue la redirección de inicio configurada. Este comportamiento se aplica a `AuthenticateMiddleware`, `AuthenticateSessionMiddleware` y `GuestMiddleware` nativos en esas páginas. Los middleware propios conservan su comportamiento.

Los middleware `Authenticate*` aplican `Cache-Control: no-store, private` a las respuestas que devuelven. Su atributo de clase `cache_control` permite cambiar ese encabezado, o usar `None` para omitir su aplicación.

### Comprobar invitado y usuario de navegador

Con el servidor iniciado, abre `http://127.0.0.1:8000/guest-offer` en una ventana sin sesión: debe mostrar la invitación. En esa misma ventana abre `/account/profile`: con el `redirect_to="/login"` del proyecto te enviará al login. Para ver el caso API de error, ejecuta:

```bash
curl --header "Accept: application/json" http://127.0.0.1:8000/account/profile
```

La respuesta esperada es `401`. Después inicia sesión mediante el formulario de la [guía de sesiones](/es/authentication/session-authentication) y vuelve a `/account/profile` en ese navegador: recibirás `200` y `{"user_id": ...}`. La cookie que conserva el navegador es la credencial; abrir otra terminal con `curl` no comparte esa cookie automáticamente. Ya autenticado, `/guest-offer` redirige al inicio configurado.

## Exigir un token y un permiso en un grupo

### Declarar el middleware de permiso

Crea `app/http/middleware/can_read_reports.py`:

```python
from typing import ClassVar

from orionis.auth.middleware import RequirePermissionMiddleware


class CanReadReports(RequirePermissionMiddleware):
    """Require the reports.read permission within the credential's scope."""

    permissions: ClassVar[tuple[str, ...]] = ("reports.read",)
    requires_all: ClassVar[bool] = True
```

Registra el grupo en `routes/api.py`:

```python
from app.http.controllers.access_examples_controller import AccessExamplesController
from app.http.middleware.can_read_reports import CanReadReports
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.support.facades import Route

Route.group(
    prefix="/api",
    middleware=[AuthenticateTokenMiddleware, CanReadReports],
    routes=[
        Route.get("/reports", [AccessExamplesController, "reports"]).authGuard("token"),
    ],
)
```

El orden expresa dos requisitos: `AuthenticateTokenMiddleware` exige una credencial válida y `CanReadReports` exige `reports.read`. Solo entonces se ejecuta `AccessExamplesController.reports`. La identidad debe tener ese permiso y un token limitado debe incluirlo entre sus abilities.

Un invitado recibe `401`. Una identidad válida sin el permiso efectivo recibe `403`. Declarar `reports.read` en un token no concede ese permiso a su propietario. La [guía de roles y permisos](/es/authentication/authorization) muestra cómo crearlo, asignarlo y revocarlo.

El mismo middleware puede asociarse a una ruta individual mediante `.middleware(AuthenticateTokenMiddleware, CanReadReports)`. Los grupos evitan repetir la lista en cada endpoint. Consulta [rutas](/es/http/routing) para grupos y herencia de middleware.

### Probar el grupo PAT

Primero ejecuta la [emisión de un token personal](/es/authentication/personal-access-tokens) para `ada@example.com`. Esa guía crea el permiso de emisión y explica cómo entregar el secreto una sola vez. Emite una credencial cuyas abilities incluyan `reports.read`. Sustituye `YOUR_PERSONAL_ACCESS_TOKEN` por ese secreto completo; no uses el id SQL ni el digest de la tabla. En PowerShell utiliza `curl.exe` si `curl` apunta a otro comando.

```bash
curl --header "Accept: application/json" --header "Authorization: Bearer YOUR_PERSONAL_ACCESS_TOKEN" http://127.0.0.1:8000/api/reports
```

Con los seeders aplicados y esa credencial, espera `200` y `{"reports":["Monthly report"]}`. Repite la petición sin `Authorization`: ahora recibe `401`. Si emites un PAT con `abilities=()` o sin `reports.read`, la misma cuenta autenticada recibe `403`. La asignación del rol y el contenido del token son dos condiciones independientes.

### Seleccionar JWT en un endpoint API

Una vez configurado el [perfil JWT opcional](/es/authentication/jwt), registra la selección y el requisito de autenticación juntos en `routes/api.py`:

```python
from app.http.controllers.access_examples_controller import AccessExamplesController
from app.http.middleware.can_read_reports import CanReadReports
from orionis.auth.middleware import AuthenticateJwtMiddleware
from orionis.support.facades import Route

Route.get(
    "/jwt/middleware-reports",
    [AccessExamplesController, "reports"],
).authGuard("jwt").middleware(AuthenticateJwtMiddleware, CanReadReports)
```

`.authGuard("jwt")` selecciona la resolución previa; `AuthenticateJwtMiddleware` exige identidad y `CanReadReports` aplica el permiso efectivo. La ruta debe ser HTTP API y no tener `.public()`. Añadir solo el middleware no cambia el selector del kernel; una combinación incompatible impide el arranque. Un JWT inválido no se reintenta como PAT. El usuario necesita `reports.read` y sus scopes JWT deben permitirlo.

Este ejemplo utiliza `/jwt/middleware-reports` para convivir con `/jwt/reports` del tutorial JWT. Con el access token de lectura emitido allí, la nueva ruta también debe devolver `200`; sin access token devuelve `401`.

El [recorrido de autorización con JWT](/es/authentication/jwt-authorization) permite probar por separado el permiso heredado de un rol, el permiso directo, la restricción de scopes y la propiedad de un recurso. Utiliza ese recorrido después de completar la emisión: una firma válida resuelve identidad, pero no sustituye esas comprobaciones.

## Permisos, roles y policies

| Middleware | Configuración de una subclase |
| --- | --- |
| `RequirePermissionMiddleware` | `permissions`: tupla no vacía; `requires_all=True` exige todos y `False` admite cualquiera. |
| `RequireRoleMiddleware` | `roles`: tupla no vacía; `requires_all=False` admite cualquiera y `True` exige todos. |
| `RequirePolicyMiddleware` | `ability`: nombre de habilidad; `resource`: clase del recurso registrado en una policy. |

Estas clases comprueban el contexto actual; no reemplazan el guard. Declara sus requisitos en clases importables, como `CanReadReports`. No se usan aliases como `"auth:token"` ni objetos construidos con parámetros en el archivo de rutas.

Para restringir una zona WEB al rol editorial, crea `app/http/middleware/editors_only.py`:

```python
from typing import ClassVar

from orionis.auth.middleware import RequireRoleMiddleware


class EditorsOnly(RequireRoleMiddleware):
    """Require editorial role membership for unrestricted credentials."""

    roles: ClassVar[tuple[str, ...]] = ("docs_middleware_editor",)
    requires_all: ClassVar[bool] = False
```

El seeder de esta página ya asignó `docs_middleware_editor` a Ada. Registra esta ruta en `routes/web.py`; utiliza el controlador creado al principio:

```python
from app.http.controllers.access_examples_controller import AccessExamplesController
from app.http.middleware.editors_only import EditorsOnly
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Route

Route.get(
    "/editor/reports",
    [AccessExamplesController, "reports"],
).middleware(AuthenticateSessionMiddleware, EditorsOnly)
```

Inicia sesión como Ada y abre `/editor/reports`: debe devolver `200`. Sin una sesión se aplica primero `AuthenticateSessionMiddleware`; con otra cuenta que no tenga `docs_middleware_editor`, el middleware de rol deniega el acceso con `403`. La [guía de roles y permisos](/es/authentication/authorization) explica cómo administrar estas asignaciones.

Para tokens con abilities limitadas, exige una capacidad concreta mediante permisos o policies: `RequireRoleMiddleware` rechaza esas credenciales incluso si el usuario pertenece al rol. Una membresía no debe ampliar el alcance de una credencial limitada.

`RequirePolicyMiddleware` evalúa una habilidad sobre la **clase** de recurso, apropiada para `create` o `viewAny`. Cuando debes comprobar un registro concreto, cárgalo en el controlador y utiliza `await Auth.authorizeResource(...)`. La [guía de policies](/es/authentication/policies) incluye registro, ejemplos de ambos casos e inyección de dependencias.

Después del middleware de ruta autoriza el miembro concreto antes de actualizarlo.

```python
from orionis.support.facades import Auth

await Auth.authorizeResource("update", member)
await member.update({"name": "Ada"})
```

## Diagnosticar una ruta protegida

Investiga el flujo en el mismo orden en que se ejecuta. No cambies todos los guards ni desactives las comprobaciones para conseguir un `200`.

1. **Confirmar ruta y método.** Ejecuta `uv run orionis route:list`. Un `404` suele indicar una URL, prefijo, método o archivo sin registrar, antes de cualquier decisión de autorización.
2. **Confirmar el mecanismo.** WEB utiliza sesión. API usa `auth.api_guard` salvo selector de ruta. Comprueba si hay `.public()`: omite la resolución automática. `.authGuard("jwt")` selecciona JWT; no exige login por sí mismo.
3. **Investigar `401`.** Para sesión, conserva la cookie creada por el login y comprueba que la cuenta sigue siendo válida. Para PAT, envía el secreto emitido completo en una sola cabecera Bearer y verifica vencimiento/revocación. Para JWT, utiliza el access token, las claves/configuración correctas y una fecha vigente; el refresh solo pertenece al cuerpo de renovación. Una cabecera Authorization duplicada en JWT devuelve `400`.
4. **Investigar `403`.** Comprueba la asignación persistida del permiso al usuario o a su rol. Después comprueba abilities/scopes: `reports.read` debe estar permitido por ambos lados. Para policies comprueba además el recurso concreto. Un rol de administrador no amplía un token limitado automáticamente.
5. **Investigar errores de navegador.** Un `302` puede ser la redirección normal de un invitado. Un `419` al enviar un formulario requiere la cookie y el token CSRF de la misma sesión; no cambies a `.public()` para ocultarlo.

| Prueba del tutorial | Resultado esperado |
| --- | --- |
| `GET /account/profile`, navegador sin sesión | `302` al login cuando se ha configurado ese destino. |
| La misma URL con `Accept: application/json`, sin sesión | `401`. |
| `GET /api/reports`, sin PAT | `401`. |
| PAT válido de Ada con `reports.read` y seeder aplicado | `200` con los reportes. |
| PAT válido con abilities vacías, aunque Ada tenga el rol | `403`. |
| `GET /editor/reports`, sesión de Ada después del seeder | `200`; un token con abilities limitadas no supera el middleware de roles. |

Para observar el estado usa la [ruta de diagnóstico de identidad](/es/authentication#consultar-la-identidad-actual), que devuelve flags e identificador y evita serializar el usuario completo. No añadas tokens, cookies ni contraseñas a las respuestas de error. Reinicia el servidor después de cambiar configuración o claves.

## Orden de los ejemplos protegidos

```mermaid
flowchart TD
    accTitle: Perfiles y middleware de acceso en Orionis
    accDescr: Las rutas WEB restauran sesión y CSRF; la ruta API selecciona PAT antes de exigir su permiso.
    W["Ruta WEB /account/profile"] --> S["Restaurar sesión"]
    S --> C["Comprobar CSRF cuando corresponda"]
    C --> I["ResolveSessionIdentityMiddleware"]
    I --> A["AuthenticateSessionMiddleware"]
    A --> WC["Controlador si está autenticado"]
    WC --> R["Aplicar cookies y guardar sesión"]
    P["Ruta API /api/reports"] --> T["ResolveTokenIdentityMiddleware"]
    T --> AT["AuthenticateTokenMiddleware"]
    AT --> M["CanReadReports: permiso efectivo reports.read"]
    M --> PC["Controlador si está autorizado"]
```

Las comprobaciones pueden detener el flujo antes del controlador. Para los errores HTTP, consulta [excepciones HTTP](/es/http/exceptions). Para respuestas, cabeceras y sesiones, utiliza sus guías correspondientes; la autenticación añade los requisitos de acceso a ese flujo.

### Crear el permiso que va a comprobar la ruta

**Asignaciones opcionales para Ada.** Si tus cuentas ya tienen capacidades equivalentes, conserva sus asignaciones y adapta el nombre de permiso del grupo. Este seeder modifica deliberadamente la autorización de la cuenta sintética de la guía de sesión, y rechaza nombres de rol ajenos; no lo ejecutes sobre una cuenta de negocio.

El texto `reports.read` es una decisión de nuestra aplicación: Orionis no conoce ese permiso de antemano. Crea el seeder siguiente en `database/seeders/s20261215000001_middleware_access.py`, con una secuencia libre posterior al seeder de cuenta de la guía de sesiones. No reutilices el nombre de un seeder que tu base ya haya ejecutado.

```python
from app.models.user import User
from orionis.auth.authorization.registrar import PermissionRegistrar
from orionis.database.seeders.seeder import Seeder
from orionis.support.facades import DB, DateTime


class MiddlewareAccessSeeder(Seeder):
    """Assign the permissions and roles used by the middleware lesson."""

    def __init__(self, registrar: PermissionRegistrar) -> None:
        """
        Store the permission registrar supplied by the container.

        Parameters
        ----------
        registrar : PermissionRegistrar
            Service managing roles, permissions and their assignments.

        Returns
        -------
        None
            Store the injected registrar for the seeder run.
        """
        self.registrar = registrar

    async def run(self) -> None:
        """
        Grant report reading and editorial membership to the demo account.

        Returns
        -------
        None
            Persist the demonstration account's access assignments.

        Raises
        ------
        ValueError
            If the session tutorial's account has not been created.
        """
        user = await User.where("email", "ada@example.com").first()
        if user is None:
            message = "Run the session demo account seeder before this seeder."
            raise ValueError(message)

        roles = ("docs_middleware_report_reader", "docs_middleware_editor")
        if await DB.table("roles").whereIn("name", roles).exists():
            message = "Choose unused middleware demonstration role names."
            raise ValueError(message)
        now = DateTime.now()
        await DB.table("roles").insert(
            [{"name": role, "created_at": now, "updated_at": now} for role in roles],
        )
        await self.registrar.grantToRole(
            "docs_middleware_report_reader",
            "reports.read",
        )
        await self.registrar.assignRole(
            user,
            "docs_middleware_report_reader",
            "docs_middleware_editor",
        )
```

Ejecuta este seeder mediante `uv run orionis seed` sobre la conexión de identidades/autorización, después de revisar los archivos pendientes. `SeederRunner` aporta su transacción; un error revierte el trabajo SQL de este seeder. El INSERT del rol es deliberadamente estricto: su restricción UNIQUE rechaza una colisión posterior a la comprobación en lugar de añadir permisos a un rol creado por otro proceso. No se adoptan cuentas de negocio ni membresías ajenas.


El seeder encuentra a Ada, crea su rol reservado `docs_middleware_report_reader`, añade `reports.read` a ese rol y asigna `docs_middleware_report_reader` y `docs_middleware_editor` al usuario. El INSERT estricto crea `docs_middleware_editor`; ese segundo rol se utilizará en el ejemplo WEB de más abajo. El seeder conserva la contraseña y el estado de la cuenta; sí modifica deliberadamente sus asignaciones de autorización.

Después de guardar el archivo, ejecuta:

```bash
uv run orionis migrate
uv run orionis auth:migrate
uv run orionis seed
```

`seed` descubre todos los seeders pendientes. Si falta `ada@example.com`, este ejemplo termina con un mensaje que te pide ejecutar primero el seeder de sesión. Repetir las asignaciones no duplica roles o permisos. Conserva las migraciones y datos existentes de tu proyecto.
