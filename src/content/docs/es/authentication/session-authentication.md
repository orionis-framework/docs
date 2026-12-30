---
title: "Autenticación con sesiones"
description: "Identidades, credenciales, formularios de login, sesiones, inicio persistente e inyección de dependencias para aplicaciones web."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


La autenticación con sesiones está orientada a aplicaciones web en las que el navegador conserva una cookie de sesión. El guard `session` recupera la identidad del almacenamiento del servidor y la publica durante la petición; la cookie de sesión no contiene el modelo del usuario ni su contraseña.

Esta guía utiliza los valores predeterminados de la sección `auth`, con configuración editable opcional en `config/auth.py`. Consulta [configuración y guards](/es/authentication/configuration-and-guards) si cambias el modelo, el campo de acceso o los destinos de redirección.

## Integrar la autenticación en tus controladores actuales

Conserva el modelo, proveedor de identidad y flujo de acceso que tu aplicación ya utiliza. Lee la identidad e inyecta el manager en tus controladores o servicios como se muestra a continuación. Si ya puedes iniciar sesión, ve directamente a las operaciones de sesión y autorización; el formulario manual, el servicio de creación de cuentas y Ada son implementaciones de referencia y comprobaciones opcionales, no una reconstrucción obligatoria del login. Los permisos se asignan deliberadamente en las guías que los necesitan.

## Leer la identidad y utilizar inyección de dependencias

La fachada se importa siempre desde `orionis.support.facades`. Estas lecturas son síncronas:

| Llamada | Resultado |
| --- | --- |
| `Auth.user()` | `IAuthenticatable` de la petición o `None`. |
| `Auth.identifier()` | Clave primaria de la identidad o `None`. |
| `Auth.check()` | `True` si la petición está autenticada. |
| `Auth.guest()` | `True` si es una petición invitada. |
| `Auth.context()` | `IAuthenticationContext` actual, implementado por `AuthenticationContext`. Lee `isAuthenticated`, `isGuest`, `identity`, `guard`, `abilities` y `credentialId` como propiedades. `identifier()` devuelve la clave de la identidad o `None`. |

Lee o vuelve a obtener el contexto después de login, logout o revocación. Un contexto retenido deja de proporcionar identidad y autorización cuando se sustituye, se cierra su scope o se utiliza desde otro scope; los metadatos del guard pueden seguir siendo legibles.

El nombre de la API es `identifier()`; no existe un alias `Auth.id`. La identidad puede leerse desde cualquier componente ejecutado en el scope de la petición. No conserves el usuario de una petición en una variable global o en un servicio compartido.

La alternativa a la fachada es inyectar `IAuthManager`. También puedes recibir `IAuthenticationContext` para consultar la identidad resuelta de esa petición. Por ejemplo, crea `app/http/controllers/session_status_controller.py`:

```python
from orionis.auth.contracts import IAuthenticationContext, IAuthManager
from orionis.http import JSONResponse, response
from orionis.http.base import BaseController


class SessionStatusController(BaseController):
    """Expose the current session's authentication state."""

    def __init__(self, auth: IAuthManager) -> None:
        """
        Initialize the controller with its injected collaborator.

        Parameters
        ----------
        auth : IAuthManager
            Authentication manager supplied by the container.

        Returns
        -------
        None
            Store the injected collaborator for subsequent actions.
        """
        self.auth = auth

    async def show(self, context: IAuthenticationContext) -> JSONResponse:
        """
        Report the authentication state resolved for this request.

        Parameters
        ----------
        context : IAuthenticationContext
            Authentication context bound to the current request.

        Returns
        -------
        JSONResponse
            JSON containing the current identity and guard state.
        """
        return response.json({
            "authenticated": self.auth.check(),
            "identifier": self.auth.identifier(),
            "guard": context.guard,
        })
```

Registra la acción en `routes/web.py`:

```python
from app.http.controllers.session_status_controller import SessionStatusController
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Route


Route.get("/account/session", [SessionStatusController, "show"]).middleware(
    AuthenticateSessionMiddleware,
)
```

El constructor recibe el manager y la acción recibe el contexto mediante sus anotaciones. Ambos consultan la misma petición; no hay que construirlos ni pasar `Request` manualmente. Las operaciones `await auth.attempt(...)`, `await auth.login(identity)` y `await auth.logout()` tienen el mismo contrato que sus equivalentes en `Auth`.

En una acción web comprueba si existe sesión y lee el valor CSRF del formulario actual.

```python
from orionis.support.facades import Auth

context = Auth.context()
signed_in = not Auth.guest()
owner_id = Auth.identifier()
form_token = request.csrfToken()
```

## Preparar la identidad y la contraseña

**Referencia para componentes ausentes.** Adapta únicamente lo que le falte al modelo o servicio de cuentas existente. El seeder posterior es opcional; no lo ejecutes si vas a usar una cuenta de pruebas que ya controlas.

Usa el modelo de identidad, la conexión SQL y el login WEB existentes. Añade los concerns, columnas o rutas siguientes solo donde falten, después de revisar la implementación actual. Conserva la base de datos, el almacén de sesiones, la cookie y la política HTTPS configurados; los ejemplos no requieren cambiar a SQLite.

Usa el origen del servidor existente y conserva su política de cookie Secure; utiliza HTTPS cuando esa política lo requiera. Deja “Recordarme” sin marcar hasta configurar su ajuste independiente más adelante. Comprueba que `bootstrap/app.py` registre `web="routes/web.py"` mediante `app.withRouting(...)` antes de `app.create()`. Si ya está registrado, consérvalo; editar un archivo de rutas que bootstrap no carga no tiene efecto.

Los archivos introducidos a continuación cumplen funciones distintas:

| Archivo | Responsabilidad |
| --- | --- |
| `database/schemas/users_v1.py` y su migración de aplicación | Definir y crear la tabla de identidad. |
| `app/models/user.py` | Exponer sus identificadores de autenticación y autorización. |
| `app/services/account_creator.py` | Hashear contraseñas antes de guardar cuentas. |
| `database/seeders/s20261215000000_session_demo.py` | Preparar una cuenta local mediante ese servicio. |
| `app/http/schemas/auth/login.py` | Validar los campos enviados por el formulario. |
| `app/http/controllers/auth/session_controller.py` | Ejecutar login y logout. |
| `routes/web.py` | Conectar URLs, acciones y middleware de acceso. |
| `resources/views/auth/*.html` | Renderizar formulario, página privada y campos CSRF. |

El modelo configurado en `auth.identity.model` debe implementar `IAuthenticatable`. En un modelo ORM se consigue con el mixin `Authenticatable`, que obtiene la clave primaria desde los metadatos del modelo y el hash desde `AUTH_PASSWORD`, cuyo valor predeterminado es `"password"`.

La aplicación de referencia ya organiza la tabla en `database/schemas/users_v1.py` y el modelo en `app/models/user.py`:

```python
from typing import ClassVar

from database.schemas.users_v1 import USERS_V1
from orionis.auth import Authenticatable, Authorizable, MustVerifyEmail
from orionis.orm import Model
from orionis.orm.schema.table import TableDefinition


class User(Model, Authenticatable, Authorizable, MustVerifyEmail):
    """Declare the application's authenticatable and verifiable identity."""

    table_definition: TableDefinition = USERS_V1

    casts: ClassVar[dict[str, str]] = {
        "active": "bool",
        "email_verified_at": "datetime",
    }
    hidden: ClassVar[list[str]] = ["password", "remember_token"]
    fillable: ClassVar[list[str]] = ["name", "email", "password", "active"]
```

Adapta el modelo existente; no necesitas crear un segundo usuario. La tabla y su migración deben existir en la conexión de base de datos configurada. Los campos relevantes para este flujo son:

| Campo | Uso |
| --- | --- |
| Clave primaria, normalmente `id` | Identificador persistido en la sesión. Se admiten claves enteras, UUID y de texto. |
| `email` | Campo de búsqueda predeterminado; se cambia con `auth.identity.username`. |
| `password` | Hash de la contraseña. El nombre se puede cambiar mediante `User.AUTH_PASSWORD`. La clave enviada a `attempt()` sigue siendo `"password"`. |
| `active` | `attempt()` y la restauración del acceso persistente exigen el booleano `True`. El cast del ejemplo es relevante si el driver entrega valores numéricos. |
| `remember_token` | Columna nullable utilizada al activar el inicio persistente; el esquema de referencia reserva 100 caracteres. |

`Authorizable` proporciona el tipo e identificador del propietario a los servicios de roles, permisos y tokens; `MustVerifyEmail` marca las cuentas que requieren el flujo de verificación incluido. Ninguno sustituye a `Authenticatable`. Consulta [autorización](/es/authentication/authorization) y [registro y recuperación](/es/authentication/account-recovery).

El proveedor de identidad busca únicamente por el campo de usuario configurado y comprueba la contraseña mediante el servicio de hashing. Añadir `{"active": True}` u otros filtros a las credenciales no añade condiciones a la consulta.

Al crear una cuenta, guarda el resultado de `await Hash.make(...)`. Por ejemplo, en `app/services/account_creator.py`:

```python
from app.models.user import User
from orionis.support.facades import Hash


class AccountCreator:
    """Create accounts from validated application data."""

    async def create(self, name: str, email: str, password: str) -> User:
        """
        Persist an active account with a hashed password.

        Parameters
        ----------
        name : str
            Validated display name for the account.
        email : str
            Validated email address supplied by the application.
        password : str
            Validated plaintext password to hash before persistence.

        Returns
        -------
        User
            Persisted account containing the encoded password hash.
        """
        user = await User.create(
            {
                "name": name,
                "email": email,
                "password": await Hash.make(password),
                "active": True,
            },
        )
        if user.getAuthIdentifier() is None:
            message = "The account could not be persisted."
            raise RuntimeError(message)
        return user
```

Este servicio presupone datos ya validados y no implementa el registro ni la verificación de correo completos. El modelo no hashea automáticamente la contraseña al asignarla. Consulta [almacenamiento de contraseñas](/es/cryptography/hashing/password-storage) para configurar el algoritmo y su coste.

En `bootstrap/app.py`, conserva los archivos de rutas existentes en el mismo registro. Completa la configuración antes de crear la aplicación.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```

<a id="local-account"></a>

### Preparar una cuenta con la que puedas iniciar sesión

**Datos opcionales para la matriz Ada.** Si tienes una cuenta autorizada de pruebas, úsala con tu login actual y omite este seeder. Los ejemplos posteriores que usan `ada@example.com` se refieren exclusivamente a esta cuenta sintética; adapta sus identificadores si utilizas otra cuenta propia. Nunca reutilices una cuenta ajena ni ejecutes seeders globales solo para seguir la guía.

Guarda primero el servicio anterior y después crea `database/seeders/s20261215000000_session_demo.py`. Utiliza una secuencia libre posterior a tus seeders existentes; [el descubrimiento de seeders](/es/database/seeders#orden-e-identidad) explica cómo se registra el nombre de archivo.

```python
from app.models.user import User
from app.services.account_creator import AccountCreator
from orionis.database import Seeder


class SessionDemoSeeder(Seeder):
    """Prepare one local account without replacing existing credentials."""

    def __init__(self, accounts: AccountCreator) -> None:
        """
        Retain the service that hashes and persists account credentials.

        Parameters
        ----------
        accounts : AccountCreator
            Application account service supplied by the container.

        Returns
        -------
        None
            Store the account creation dependency.
        """
        self.accounts = accounts

    async def run(self) -> None:
        """
        Create the local demonstration account when its address is unused.

        Returns
        -------
        None
            Persist a new account or reject an address already in use.

        Raises
        ------
        ValueError
            If the exercise address already belongs to another account.
        """
        if await User.where("email", "ada@example.com").exists():
            message = "Choose an unused session demonstration email address."
            raise ValueError(message)
        await self.accounts.create(
            "Ada Lovelace",
            "ada@example.com",
            "LocalPassword123!",
        )
```

La columna utilizada para localizar la identidad debe tener una restricción UNIQUE efectiva. La comprobación previa mejora el mensaje y el INSERT estricto rechaza duplicados simultáneos; no cambia la contraseña ni el estado de otra cuenta.

El contenedor construye el seeder e inyecta `AccountCreator`. Su `run()` no recibe parámetros adicionales por método. Desde la raíz del proyecto, ejecuta:

```bash
uv run orionis migrate
uv run orionis auth:migrate
uv run orionis seed
```

`migrate` crea la tabla `users` de la aplicación; `auth:migrate` prepara el almacenamiento de permisos, PAT y recuperación; `seed` ejecuta todos los seeders pendientes de la aplicación, incluido este. Una tabla existente sigue necesitando su historial original de migraciones. No añadas otra migración de creación de usuarios a una aplicación ya migrada.

Para este ejercicio local, inicia sesión con **`ada@example.com` / `LocalPassword123!`**. El seeder asigna `active=True` de forma explícita para probar sesiones sin verificar correo. Estas credenciales de demostración publicadas corresponden únicamente a una aplicación local desechable. Si el correo ya existe, el seeder se detiene sin adoptarlo. Elige una dirección libre y actualiza también las referencias posteriores en PAT y middleware antes de la primera ejecución. Modificar un seeder ya registrado como aplicado no lo ejecuta otra vez. El flujo habitual de registro se explica en [verificación de cuentas](/es/authentication/account-recovery#verificación-del-correo).

## Crear un formulario y un controlador de acceso

**Alternativa si falta login propio.** Conserva tu controlador, rutas, vistas y redirecciones actuales si ya implementan este flujo. El siguiente conjunto completo muestra cómo añadirlo cuando falta; `/login` y `/home` son convenciones de este ejemplo, no rutas exigidas por el guard.

El siguiente ejemplo implementa sus propias rutas. Si tu `routes/web.py` ya llama a `Route.auth()`, utiliza la [alternativa integrada](#utilizar-las-rutas-integradas) o sustituye esas definiciones antes de copiarlo, para no duplicar `/login` y `/logout`.

### Validar las credenciales

Crea `app/http/schemas/auth/login.py`:

```python
from orionis.schemas import Schema
from orionis.schemas.constraints import Email, MinLength
from orionis.schemas.fields import Field, Nullable


class LoginSchema(Schema):
    """Validate the credentials submitted by the login form."""

    email: Field[str, Email()]
    password: Field[str, MinLength(8)]
    remember: Nullable[str] = None
```

El kernel valida el payload e inyecta `LoginSchema` en la acción. Un checkbox HTML marcado envía `"on"`; uno sin marcar no envía el campo. Por eso el ejemplo compara explícitamente el valor y no convierte cualquier cadena a `bool`. El mínimo de ocho caracteres es la política de este formulario; el proveedor comprueba además sus límites de credenciales. Consulta [validación](/es/validation).

### Procesar login, área privada y logout

Crea `app/http/controllers/auth/session_controller.py`:

```python
from app.http.schemas.auth.login import LoginSchema
from orionis.http import HttpResponse, response
from orionis.http.base import BaseController
from orionis.support.facades import Auth, View


class SessionController(BaseController):
    """Handle browser sign-in, private pages and sign-out."""

    async def loginForm(self) -> HttpResponse:
        """
        Render the browser sign-in form.

        Returns
        -------
        HttpResponse
            HTML sign-in form.
        """
        return await View.make("auth.login")

    async def login(self, payload: LoginSchema) -> HttpResponse:
        """
        Authenticate the submitted credentials and redirect the browser.

        Parameters
        ----------
        payload : LoginSchema
            Validated credentials or recovery data supplied by the client.

        Returns
        -------
        HttpResponse
            Redirect to the private page or back to the form with errors.
        """
        authenticated = await Auth.attempt(
            {"email": payload.email, "password": payload.password},
            remember=payload.remember == "on",
        )
        if not authenticated:
            return (
                response.redirect("/login", 303)
                .withInput({"email": payload.email})
                .withErrors({"email": "These credentials do not match our records."})
            )
        return response.redirect("/home", 303)

    async def home(self) -> HttpResponse:
        """
        Render the authenticated account page.

        Returns
        -------
        HttpResponse
            HTML page for the authenticated identity.
        """
        return await View.make("auth.home", user=Auth.user())

    async def logout(self) -> HttpResponse:
        """
        Invalidate the browser login and redirect to sign-in.

        Returns
        -------
        HttpResponse
            Redirect after clearing authentication state.
        """
        await Auth.logout()
        return response.redirect("/login", 303)
```

`Auth.attempt()` devuelve `bool`, no el usuario. Cuando devuelve `True`, `Auth.user()` y `Auth.identifier()` ya reflejan la identidad en esa misma petición. El error del ejemplo es idéntico para usuario inexistente, contraseña incorrecta o cuenta inactiva. Solo se conserva el email para volver a rellenar el formulario.

### Registrar las rutas web

En `routes/web.py`:

```python
from app.http.controllers.auth.session_controller import SessionController
from orionis.auth.middleware import AuthenticateSessionMiddleware, GuestMiddleware
from orionis.support.facades import Route


Route.group(middleware=GuestMiddleware, routes=[
    Route.get("/login", [SessionController, "loginForm"]).name("login"),
    Route.post("/login", [SessionController, "login"]),
])

Route.group(middleware=AuthenticateSessionMiddleware, routes=[
    Route.get("/home", [SessionController, "home"]).name("home"),
    Route.post("/logout", [SessionController, "logout"]).name("logout"),
])
```

El pipeline web ya inicia la sesión, comprueba CSRF y resuelve la identidad. `GuestMiddleware` reserva el formulario para invitados. `AuthenticateSessionMiddleware` exige autenticación antes de ejecutar las acciones privadas; resolver una identidad por sí solo permite invitados. El logout es una operación POST protegida con CSRF.

### Crear las vistas

Guarda el formulario en `resources/views/auth/login.html`:

```jinja
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>Sign in</title>
</head>
<body>
    <h1>Sign in</h1>
    {% if errors.has("email") %}
        <p role="alert">{{ errors.first("email") }}</p>
    {% endif %}
    <form method="post" action="/login">
        {% csrf %}
        <label>
            Email
            <input type="email" name="email" value="{{ old('email', '') }}"
                   autocomplete="username" required>
        </label>
        <label>
            Password
            <input type="password" name="password" minlength="8"
                   autocomplete="current-password" required>
        </label>
        <label>
            <input type="checkbox" name="remember">
            Remember me
        </label>
        <button type="submit">Sign in</button>
    </form>
</body>
</html>
```

Y el área privada en `resources/views/auth/home.html`:

```jinja
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>Account</title>
</head>
<body>
    <h1>Hello, {{ user.name }}</h1>
    <p>Account identifier: {{ auth().identifier() }}</p>
    <form method="post" action="/logout">
        {% csrf %}
        <button type="submit">Sign out</button>
    </form>
</body>
</html>
```

Abre `/login`, introduce una cuenta persistida con contraseña hasheada y confirma el formulario. Tras el éxito, la redirección GET a `/home` utiliza la nueva cookie de sesión y renderiza un nuevo token CSRF. Si envías peticiones JavaScript a estas rutas, conserva las cookies y presenta ese token en `X-CSRF-Token` o en un campo `_csrf`; el token anterior al login deja de ser válido.

Los helpers `auth()`, `old()` y `errors` y la etiqueta `{% csrf %}` están incluidos en el motor de vistas. Consulta [globals de vistas](/es/views/globals) para sus variantes.

<a id="try-the-session"></a>

### Ejecutar el flujo completo en el navegador

**Comprobación opcional del formulario de referencia.** Usa el servidor y origen actuales, y una cuenta de pruebas propia. Si conservaste otro login o página privada, sustituye las rutas de esta secuencia por las de tu aplicación; no necesitas crear Ada ni repetir migraciones.

Usa el servidor y origen que ya están en ejecución. Solo si tu proceso está detenido, este es un ejemplo de arranque local; conserva el comando, TLS y puerto habituales de tu proyecto:

```bash
uv run orionis serve
```

Utiliza el origen que imprima el servidor; las URLs siguientes suponen `http://localhost:8000`.

1. Abre `/home` en una ventana privada. Como invitado recibes `302` a `/login` con la redirección configurada arriba. Un cliente que solicita JSON recibe `401` en su lugar.
2. Abre `/login`. La respuesta HTML `200` entrega una cookie de sesión y un campo oculto `_csrf` desde `{% csrf %}`. El navegador conserva la cookie y envía ambos automáticamente.
3. Envía las credenciales de tu cuenta de pruebas propia. Solo para el fixture opcional de Ada, utiliza `ada@example.com` y `LocalPassword123!`, dejando “Recordarme” sin marcar. Este controlador manual responde `303` a `/home`. El navegador sigue la redirección y la página muestra el nombre e identificador de Ada. El servidor entrega la cookie de sesión rotada; el formulario privado contiene ahora otro token CSRF.
4. Escribe una contraseña incorrecta desde una sesión invitada nueva. El controlador redirige a `/login` y muestra el error genérico de credenciales. Ocurre lo mismo con direcciones desconocidas y cuentas inactivas. Los campos inválidos se rechazan antes de ejecutar la acción.
5. Pulsa **Sign out** en `/home`. El formulario envía `POST /logout` con el valor CSRF vigente; el `303` vuelve a `/login`. Una navegación posterior a `/home` ya no encuentra esa sesión autenticada.

En un cliente HTTP como curl o Postman, conserva las cookies entre peticiones, obtén primero `_csrf` del formulario GET y envíalo junto a `email` y `password` como datos de formulario en el POST. Tras un login correcto, vuelve a consultar `/home` y sustituye el CSRF guardado por el nuevo valor del formulario antes de otra escritura. Un token CSRF ausente o anterior al login produce `419`; enviar solo correo y contraseña no basta. No fabriques la cookie de sesión manualmente.

Con la alternativa integrada `Route.auth()` se conservan campos y rotación, pero su login predeterminado responde `302` y su logout redirige a `/`. La página de inicio la aporta tu aplicación; `Route.auth()` no la registra.

## Qué realiza el guard de sesión

`SessionGuard` implementa `ISessionGuard` y utiliza la sesión adjunta a `request.state.session`. No crea un almacenamiento de autenticación independiente.

```mermaid
flowchart TD
    accTitle: Inicio de sesión de navegador en Orionis
    accDescr: El pipeline comprueba CSRF y credenciales, rota la sesión y restaura la identidad en la siguiente petición.
    A["GET /login"] --> B["Sesión + token CSRF"]
    B --> C["Formulario con csrf"]
    C --> D["POST /login"]
    D --> E["Validar CSRF y LoginSchema"]
    E --> F["Buscar identidad y comprobar hash"]
    F --> G{"Credenciales válidas y active=True"}
    G -- No --> H["Redirigir con error genérico"]
    G -- Sí --> I["Emitir o revocar recuerdo según remember"]
    I --> J["Rotar sesión y token CSRF"]
    J --> K["Guardar identificador y huella del hash"]
    K --> L["Publicar contexto autenticado y redirigir"]
    L --> M["Siguiente petición: restaurar sesión"]
    M --> N["Recuperar identidad y comprobar huella"]
    N --> O["Middleware de acceso y controlador"]
```

En el login se rota el identificador de sesión, se guarda la clave del usuario y una huella del hash de su contraseña, y se genera un nuevo token CSRF. En la siguiente petición el guard vuelve a consultar la identidad y compara esa huella; si el usuario ya no existe o cambió su hash, elimina los datos de autenticación e intenta restaurar un recuerdo válido, si existe.

El acceso con contraseña y la restauración mediante cookie persistente requieren que el atributo `active` de la identidad sea exactamente `True`. En las peticiones siguientes, el guard de sesión vuelve a cargar la identidad y comprueba la huella de la contraseña. Si `active` existe y tiene un valor distinto de `True`, descarta el acceso almacenado en la sesión. Una identidad sin ese atributo supera esta comprobación de estado al restaurar una sesión existente.

## Inicio persistente: remember me

`remember=True` permite recuperar la autenticación cuando la sesión ya no contiene un identificador. Es una credencial distinta de la cookie normal de sesión y solo se emite tras verificar la contraseña con `attempt()`.

La configuración está en `auth.remember` dentro de `config/auth.py`:

| Opción | Valor predeterminado | Efecto |
| --- | --- | --- |
| `cookie` | `"orionis_remember"` | Nombre de la cookie persistente; debe diferir de la cookie de sesión. |
| `lifetime` | `43200` minutos | Plazo del recuerdo, equivalente a 30 días. |
| `secure` | `True` | Exige HTTPS para emitir y restaurar el recuerdo. |

Con la configuración predeterminada puedes probar un login normal sobre HTTP local **sin marcar** “Remember me”. Si marcas la opción, debes usar HTTPS. Para probar exclusivamente en un entorno local HTTP puedes establecer `AUTH_REMEMBER_SECURE=bool:false` en su archivo de entorno; consulta [configuración](/es/authentication/configuration-and-guards). No confundas esta opción con `SESSION_SECURE`, que configura la otra cookie.

El comportamiento real es:

1. Después de comprobar credenciales y `active`, el componente de inicio persistente genera un secreto aleatorio y almacena su digest en `remember_token`, vinculado al usuario, al vencimiento y al hash de la contraseña.
2. El navegador recibe una cookie host-only, `HttpOnly`, `SameSite=Lax`, con path `/` y `Max-Age` según el tiempo configurado.
3. Sin identidad de sesión, el guard valida la cookie y el digest, rota el secreto y crea una nueva sesión autenticada. La rotación conserva el vencimiento original: navegar no prolonga indefinidamente los 30 días.
4. Un nuevo login con `remember=True` sustituye el recuerdo anterior del usuario. Solo hay un digest por identidad; no es un registro independiente por dispositivo.
5. Un login correcto con `remember=False` revoca el recuerdo almacenado y expira su cookie. `logout()` también revoca el recuerdo y elimina la cookie.
6. Cambiar el hash de contraseña invalida el recuerdo anterior, porque el digest está ligado a ese hash.

El proveedor debe poder actualizar `remember_token`; una columna ausente o un fallo de persistencia impide emitir el recuerdo y produce `AuthException`. No leas ni construyas la cookie manualmente.

## Login de una identidad previamente verificada y logout

`await Auth.login(identity)` inicia una sesión para una identidad ya persistida que tu aplicación verificó por otro flujo confiable. **No comprueba contraseña ni `active` y no emite un recuerdo**; no lo uses con un identificador recibido del cliente sin verificarlo.

A diferencia del método síncrono de bajo nivel `SessionGuard.login(request, identity)`, el método público del manager es asíncrono: coordina la operación y publica inmediatamente el nuevo contexto.

`await Auth.logout()` revoca el recuerdo, elimina identificador y huella, invalida la sesión y convierte el contexto actual en invitado. El middleware web aplica la eliminación de las cookies a la respuesta. Para este flujo no basta con borrar una variable, eliminar la cookie en JavaScript o redirigir a `/login`.

Consulta `request.csrfToken()` en la misma petición. Al iniciar sesión, el token CSRF se renueva. En cuanto `await Auth.logout()` invalida la sesión, el método devuelve `None`, antes de que el navegador reciba la respuesta. La revocación de un token personal o una credencial de renovación JWT es una operación independiente.

`attempt()`, `login()` y `logout()` del manager siempre operan con el guard de sesión, incluso si `auth.default` es `"token"`. Necesitan una petición HTTP activa; el login además necesita la sesión del pipeline web. Para clientes API utiliza [tokens personales](/es/authentication/personal-access-tokens) o el mecanismo opcional [JWT](/es/authentication/jwt).

Llama a este servicio solo después de verificar la identidad en el flujo de sesión web existente. Nunca aceptes un identificador de cuenta arbitrario como prueba.

```python
from orionis.support.facades import Auth

async def start_session(verified_identity):
    await Auth.login(verified_identity)
    assert Auth.check()
```

## Utilizar las rutas integradas

Si prefieres las pantallas y los controladores incluidos, registra una sola vez en `routes/web.py`:

```python
from orionis.support.facades import Route


Route.auth()
```

Este helper añade login/logout, registro, verificación de correo y recuperación de contraseña. No protege automáticamente tus otras páginas: aplica `AuthenticateSessionMiddleware` donde corresponda.

Puedes personalizar el controlador de acceso mediante `Route.auth(login_controller=LoginController)`; debe proporcionar las acciones `index`, `login` y `logout` que utiliza el helper. El ejemplo manual de esta página usa `loginForm` y por eso no se pasa directamente como sustituto.

Consulta el [catálogo de rutas y pantallas integradas](/es/authentication/account-recovery) y los [middlewares de autenticación](/es/authentication/middleware).

### Accesores del contrato de identidad

`Authenticatable` implementa los accesores del modelo: `getAuthIdentifierName()` devuelve el nombre del atributo de clave primaria, `getAuthIdentifier()` devuelve su valor (o `None` si ese atributo no está definido) y `getAuthPassword()` devuelve el hash guardado, o `""` si el atributo está ausente o no es texto. Son métodos síncronos. Define la constante de clase `AUTH_PASSWORD` si el hash utiliza otro atributo; el predeterminado es `"password"`. No incluyas el resultado de `getAuthPassword()` en una respuesta HTTP.

Prueba el modelo persistido sin imprimir el hash de la contraseña.

```python
key = user.getAuthIdentifierName()
assert getattr(user, key) == user.getAuthIdentifier()
assert user.getAuthPassword()
```
