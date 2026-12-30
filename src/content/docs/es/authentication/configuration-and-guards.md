---
title: "Configuración y guards"
description: "Configura identidades, sesiones, tokens personales, JWT opcional y recuperación desde config/auth.py."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Un **guard** es el componente que comprueba la credencial presentada y devuelve una identidad. Orionis incluye `session`, `token` para tokens personales y `jwt` opcional. El guard responde quién está haciendo la petición; los permisos y las policies deciden qué puede hacer esa identidad.

## Empezar con una configuración mínima

Revisa la configuración efectiva de tu aplicación existente y conserva su proveedor, modelo, conexión y rutas. Añade o modifica opciones únicamente si el mecanismo elegido lo necesita; no se requiere un guard personalizado. La [referencia de sesión](/es/authentication/session-authentication) explica los contratos cuando falta alguno, y sus cuentas sintéticas son comprobaciones opcionales.

1. Abre `.env` en la raíz de esa aplicación.
2. Confirma el modelo y conserva sesión para navegador y PAT para API:

Los bloques de entorno siguientes son referencias para cambios deliberados del componente, no requisitos de estos ejercicios. Conserva la configuración efectiva actual; no copies un bloque encima del entorno ni cambies la base predeterminada, las sesiones o la política de autenticación para reproducir una muestra.

```dotenv
AUTH_MODEL=app.models.user.User
AUTH_GUARD=session
AUTH_API_GUARD=token
AUTH_JWT_ENABLED=bool:false
```

3. Si `config/auth.py` existe, verifica que sus `Env.get(...)` siguen leyendo esas variables. Un valor escrito directamente en el constructor prevalece sobre su valor predeterminado de entorno.
4. Comprueba los almacenes ya existentes. Prepara únicamente tablas que falten en la conexión configurada; conserva el historial y revisa todos los pendientes antes de aplicar migraciones o seeders. No se necesita ejecutar `migrate` o `seed` para consultar la configuración.
5. Solo después de cambiar configuración, recarga los procesos existentes mediante el flujo habitual del proyecto. Consulta la [identidad actual](/es/authentication#consultar-la-identidad-actual) en el origen y con el guard realmente configurados; no impongas `token` si tu aplicación ha elegido otro.

Estas cuatro variables no crean cuentas, rutas de login ni permisos. `AUTH_API_GUARD=token` elige quién interpreta el Bearer; el middleware de una ruta decide si acepta invitados. JWT se habilita más adelante siguiendo su [tutorial completo](/es/authentication/jwt), que añade claves, permisos y renovación paso a paso.

<a id="los-dos-guards-nativos"></a>

## Guards nativos

| Guard | Credencial y resolución | Uso habitual |
| --- | --- | --- |
| `session` | Restaura el identificador y la huella de autenticación de la sesión. También puede restaurar el acceso mediante la credencial «recordarme». | Páginas de navegador y formularios WEB. |
| `token` | Lee `Authorization: Bearer <token>`, valida su hash y vigencia, y resuelve su propietario. | APIs, aplicaciones cliente e integraciones. |
| `jwt` | Verifica la firma RSA, el perfil y la vigencia del JWT, y vuelve a resolver su propietario. | APIs que necesitan acceso breve y renovación rotatoria. Requiere habilitación explícita. |

El guard de sesión dispone además de operaciones para comprobar usuario y contraseña e iniciar o cerrar el acceso. Los guards `token` y `jwt` comprueban una credencial ya emitida; no verifican una contraseña en cada llamada.

En rutas no públicas, el kernel instala `ResolveSessionIdentityMiddleware` en WEB, después de sesión y CSRF. En API selecciona `ResolveTokenIdentityMiddleware` o `ResolveJwtIdentityMiddleware` mediante `auth.api_guard`, con prioridad para `.authGuard("token")` o `.authGuard("jwt")` de la ruta. La selección es explícita: no intenta interpretar un JWT como PAT ni prueba otro guard si falla.

Los resolvers permiten invitados sin credencial; una credencial presentada pero inválida puede rechazar la petición antes del controlador. Exige identidad con `AuthenticateSessionMiddleware`, `AuthenticateTokenMiddleware` o `AuthenticateJwtMiddleware`. `.public()` omite el perfil automático de sesión, CSRF e identidad, aunque conserva los middleware añadidos expresamente a la ruta. `.authGuard()` y el perfil JWT solo se admiten en rutas HTTP API no públicas; el arranque rechaza resolvers incompatibles.

`Auth.guard()` devuelve el guard predeterminado de configuración. `Auth.guard("session")`, `Auth.guard("token")` o `Auth.guard("jwt")` seleccionan uno explícitamente; obtener ese objeto no autentica por sí solo la petición. Cuando se llama sin guard explícito, `AuthenticateMiddleware` reutiliza el guard del contexto ya establecido por el kernel.

### Seguir la selección de una petición

Al recibir una petición, lee esta tabla de arriba abajo según el archivo de la ruta. WEB y API describen cómo fue registrada la ruta en `bootstrap/app.py`, no el formato de su URL ni el cliente que la llama.

| Registro de la ruta | Credencial que se comprueba automáticamente | Cómo exigir identidad |
| --- | --- | --- |
| `routes/web.py`, sin `.public()` | Sesión del navegador; una cabecera Bearer no la sustituye. | `AuthenticateSessionMiddleware`. |
| `routes/api.py`, sin selector propio | El guard de `AUTH_API_GUARD`, inicialmente PAT (`token`). | `AuthenticateTokenMiddleware` para PAT o `AuthenticateJwtMiddleware` para JWT. |
| Ruta API con `.authGuard("token")` | PAT, aunque el valor API global sea `jwt`. | `AuthenticateTokenMiddleware`. |
| Ruta API con `.authGuard("jwt")` | Access JWT, si el perfil está habilitado. | `AuthenticateJwtMiddleware`. |
| Ruta con `.public()` | Ninguna identidad automática; los middlewares explícitos permanecen. | Diseña su prueba de acceso expresamente, como el secreto de renovación del tutorial JWT. |

Por ejemplo, cambiar `AUTH_GUARD` a `jwt` no hace que `/login` acepte un JWT ni cambia el guard API. No elijas el guard a partir de un campo enviado por el cliente. Un PAT y un JWT viajan en una cabecera de aspecto similar, pero sus comprobaciones son diferentes y no se prueban sucesivamente.

En `routes/api.py`, deja pública la comprobación de estado y selecciona el guard de token solo para la acción privada. Ambos controladores pertenecen a tu aplicación.

```python
Route.get("/api/status", status).public()
Route.get("/api/me", profile).authGuard("token")
```

## El archivo config/auth.py

El archivo es opcional: sin él se utilizan las entidades del core y sus variables de entorno. Si necesitas declararlo, ejecuta `uv run orionis bootstrap:config auth`. La clase `BootstrapAppAuth` reúne las opciones; modifica sus campos existentes:

```python
from dataclasses import dataclass, field
from orionis.environment import Env
from orionis.foundation.config.auth import (
    Auth,
    Guards,
    Identity,
    Jwt,
    PasswordReset,
    RememberAuth,
    SessionAuth,
    Tokens,
)

@dataclass(frozen=True, kw_only=True)
class BootstrapAppAuth(Auth):
    """Set application defaults for session, personal access token and JWT guards."""

    default: Guards | str = field(
        default_factory=lambda: Env.get("AUTH_GUARD", Guards.SESSION),
    )

    api_guard: Guards | str = field(
        default_factory=lambda: Env.get("AUTH_API_GUARD", Guards.TOKEN),
    )

    identity: Identity | dict = field(
        default_factory=lambda: Identity(
            model=Env.get("AUTH_MODEL", "app.models.user.User"),
            username=Env.get("AUTH_USERNAME", "email"),
        ),
    )

    session: SessionAuth | dict = field(
        default_factory=lambda: SessionAuth(
            key=Env.get("AUTH_SESSION_KEY", "_auth_identifier"),
            redirect_to=Env.get("AUTH_REDIRECT_TO", "/login"),
            home=Env.get("AUTH_HOME", "/home"),
        ),
    )

    tokens: Tokens | dict = field(
        default_factory=lambda: Tokens(
            table=Env.get("AUTH_TOKEN_TABLE", "personal_access_tokens"),
            expiration=Env.get("AUTH_TOKEN_EXPIRATION", None),
            secret_bytes=Env.get("AUTH_TOKEN_SECRET_BYTES", 40),
        ),
    )

    jwt: Jwt | dict = field(
        default_factory=lambda: Jwt(
            enabled=Env.get("AUTH_JWT_ENABLED", False),
            issuer=Env.get("AUTH_JWT_ISSUER", ""),
            audience=Env.get("AUTH_JWT_AUDIENCE", ""),
            client_id=Env.get("AUTH_JWT_CLIENT_ID", ""),
            algorithm=Env.get("AUTH_JWT_ALGORITHM", "PS256"),
            public_keys=Env.get("AUTH_JWT_PUBLIC_KEYS", {}),
            private_key=Env.get("AUTH_JWT_PRIVATE_KEY", None),
            active_kid=Env.get("AUTH_JWT_ACTIVE_KID", None),
            access_ttl=Env.get("AUTH_JWT_ACCESS_TTL", 300),
            leeway=Env.get("AUTH_JWT_LEEWAY", 30),
            refresh_ttl=Env.get("AUTH_JWT_REFRESH_TTL", 2592000),
            refresh_idle_ttl=Env.get("AUTH_JWT_REFRESH_IDLE_TTL", 604800),
            allowed_scopes=Env.get("AUTH_JWT_ALLOWED_SCOPES", ()),
            connection=Env.get("AUTH_JWT_CONNECTION", None),
            families_table=Env.get("AUTH_JWT_FAMILIES_TABLE", "jwt_refresh_families"),
            refresh_table=Env.get("AUTH_JWT_REFRESH_TABLE", "jwt_refresh_tokens"),
        ),
    )

    passwords: PasswordReset | dict = field(
        default_factory=lambda: PasswordReset(
            expiration=Env.get("AUTH_PASSWORD_RESET_EXPIRATION", 60),
            throttle=Env.get("AUTH_PASSWORD_RESET_THROTTLE", 60),
            table=Env.get("AUTH_PASSWORD_RESET_TABLE", "password_reset_tokens"),
        ),
    )

    remember: RememberAuth | dict = field(
        default_factory=lambda: RememberAuth(
            cookie=Env.get("AUTH_REMEMBER_COOKIE", "orionis_remember"),
            lifetime=Env.get("AUTH_REMEMBER_LIFETIME", 43200),
            secure=Env.get("AUTH_REMEMBER_SECURE", True),
        ),
    )
```

El `Auth` importado de `orionis.foundation.config.auth` es la entidad de configuración; la fachada de ejecución pertenece a `orionis.support.facades`. Los campos son entidades tipadas e inmutables. También aceptan diccionarios con los nombres de sus opciones, que se normalizan a esas entidades. La configuración se prepara durante el arranque; cambiar una instancia aislada no reconfigura los servicios de una aplicación que ya está funcionando. Reinicia los workers tras cambiar configuración o claves. Si configuras mediante `Application.withConfigAuth()`, evita una clase descubierta para la misma sección: la configuración local de `config/` tiene prioridad.

Si configuras la aplicación por código, define el guard antes de crearla. En el arranque consulta solo la opción elegida.

```python
app.withConfigAuth(default="session", api_guard="token")
app.create()
api_guard = app.config("auth.api_guard")
```

### default: guard predeterminado

`default` admite `Guards.SESSION`, `Guards.TOKEN`, `Guards.JWT` o los nombres `"session"`, `"token"` y `"jwt"`; JWT requiere `jwt.enabled=True`. Las cadenas de configuración se normalizan a su valor canónico. Su variable de entorno es `AUTH_GUARD` y el valor predeterminado del proyecto es `session`.

Este ajuste no convierte las rutas WEB en API ni añade sesiones a las rutas API. El kernel elige el flujo por el contexto en el que se registró la ruta. Además, `Auth.attempt()` siempre es una operación de sesión, aunque el guard predeterminado sea `token`.

### api_guard: selección de credencial en API

`api_guard` admite `"token"` o `"jwt"`, lee `AUTH_API_GUARD` y vale `token` de forma predeterminada. Elige el resolver automático de las rutas API no públicas sin cambiar `default` ni las rutas WEB. Una ruta puede prevalecer con `.authGuard("token")` o `.authGuard("jwt")`; seleccionar JWT deshabilitado produce un error de configuración durante el arranque.

### jwt: perfil opcional de acceso y renovación

`Jwt` concentra las dieciséis opciones `AUTH_JWT_*`, disponibles tanto con la configuración del core como con el archivo de aplicación anterior. Está deshabilitado de forma predeterminada y no hace obligatoria la dependencia PyJWT. Para habilitarlo instala el extra `jwt` de la dependencia Orionis existente, conservando su restricción de versión y provisiona identificadores de confianza y claves RSA; `APP_KEY` y los secretos PAT no son claves JWT. La [guía JWT](/es/authentication/jwt) detalla cada opción, el modo verificador y las tablas del emisor.

### identity: el modelo del usuario

| Opción | Valor del proyecto | Propósito |
| --- | --- | --- |
| `model` | `"app.models.user.User"` | Ruta de importación de la clase que representa al usuario. Lee `AUTH_MODEL`. |
| `username` | `"email"` | Atributo utilizado para buscar al usuario con las credenciales proporcionadas. Lee `AUTH_USERNAME`. |

El proveedor nativo requiere una clase ORM concreta que implemente `IAuthenticatable`; el concern `Authenticatable` proporciona su implementación habitual. Para permisos y tokens, utiliza también `Authorizable`. Los ejemplos completos del modelo, sus columnas y el hashing están en [autenticación con sesiones](/es/authentication/session-authentication).

`username` determina la clave que el proveedor busca en el diccionario de credenciales. Si configuras `"username"`, ese atributo debe existir en el modelo y tu login debe proporcionar `{"username": ..., "password": ...}`. La contraseña se verifica mediante el servicio de hashing y el contrato del modelo; no se compara con texto guardado directamente.

### session: estado de autenticación WEB

| Opción | Valor en config/auth.py | Propósito |
| --- | --- | --- |
| `key` | `"_auth_identifier"` | Clave de sesión que guarda el identificador autenticado. Lee `AUTH_SESSION_KEY`. |
| `redirect_to` | `"/login"` | Destino de invitados de navegador cuando se exige autenticación de sesión. Lee `AUTH_REDIRECT_TO`. |
| `home` | `"/home"` | Destino usado por el login nativo y `GuestMiddleware` para usuarios ya autenticados. Lee `AUTH_HOME`. |

`redirect_to=None` permite responder con `401` en lugar de redirigir. Los clientes JSON/AJAX reciben `401` aunque haya un destino de login. La entidad base `SessionAuth()` usa `None` como valor de `redirect_to`; el archivo del proyecto mostrado arriba lo establece expresamente en `"/login"`.

El driver, la cookie, el cifrado y la duración de la sesión pertenecen a `config/session.py`. Consulta [sesiones HTTP](/es/sessions). Estas opciones de autenticación no sustituyen esa configuración.

### tokens: credenciales personales para API

| Opción | Valor predeterminado | Propósito |
| --- | --- | --- |
| `table` | `"personal_access_tokens"` | Tabla de credenciales emitidas. Lee `AUTH_TOKEN_TABLE`. |
| `expiration` | `None` | Duración en **minutos** usada al emitir un token cuando no se proporciona `expires_at`. Lee `AUTH_TOKEN_EXPIRATION`. |
| `secret_bytes` | `40` | Bytes aleatorios utilizados para generar el secreto. Lee `AUTH_TOKEN_SECRET_BYTES`. |

`expiration` admite `None` o un entero positivo; `None` permite tokens sin vencimiento automático. `secret_bytes` debe ser un entero entre `32` y `128`. Las credenciales pueden revocarse independientemente de su expiración. Emisión, almacenamiento y envío se explican en [autenticación con tokens](/es/authentication/personal-access-tokens).

Solo si falta el almacenamiento requerido, [`auth:migrate`](/es/database/commands#auth-migrate) crea la tabla de tokens configurada desde la definición del framework. Prepara también las cinco tablas de autorización y la tabla configurada de recuperación de contraseñas. Usa la conexión SQL predeterminada y su prefijo, conserva registros existentes y no admite `--database`. Un emisor JWT habilitado añade las dos tablas de renovación en `auth.jwt.connection`, o en la conexión predeterminada cuando es `None`; un verificador sin clave privada no las crea. El comando conserva tablas existentes: **no actualiza su esquema**. La identidad y sus migraciones siguen en la aplicación; el comando no crea usuarios ni inserta roles, permisos o asignaciones.

### passwords: recuperación de contraseña

| Opción | Valor predeterminado | Propósito |
| --- | --- | --- |
| `expiration` | `60` | Vigencia del token de recuperación, en **minutos**. Lee `AUTH_PASSWORD_RESET_EXPIRATION`. |
| `throttle` | `60` | Intervalo mínimo para emitir otro token de la misma cuenta, en **segundos**. Lee `AUTH_PASSWORD_RESET_THROTTLE`. |
| `table` | `"password_reset_tokens"` | Tabla de tokens de recuperación. Lee `AUTH_PASSWORD_RESET_TABLE`. |

Los dos límites deben ser enteros positivos. El token de recuperación es una credencial diferente del token Bearer de API. El broker y las rutas nativas se explican en [recuperación y verificación](/es/authentication/account-recovery).

`auth:migrate` crea `auth.passwords.table` desde el esquema del core. Su nombre y el de `auth.tokens.table` deben ser distintos entre sí y de `permissions`, `roles`, `model_has_permissions`, `model_has_roles` y `role_has_permissions`, sin distinguir mayúsculas; en un emisor JWT también se comprueban las tablas de renovación en su conexión. Una colisión se rechaza antes de crear tablas. Cambiar el nombre configurado no traslada registros existentes. Consulta la [preparación del almacenamiento de autenticación](/es/database/migrations#authentication-storage).

### remember: acceso persistente opcional

| Opción | Valor predeterminado | Propósito |
| --- | --- | --- |
| `cookie` | `"orionis_remember"` | Nombre de la cookie persistente. Lee `AUTH_REMEMBER_COOKIE`. |
| `lifetime` | `43200` | Vigencia en **minutos**, equivalente a 30 días. Lee `AUTH_REMEMBER_LIFETIME`. |
| `secure` | `True` | Exige transporte HTTPS para emitir la credencial. Lee `AUTH_REMEMBER_SECURE`. |

Esta cookie es independiente de la cookie de sesión. Se utiliza cuando el login llama a `Auth.attempt(credentials, remember=True)`; no se activa solo por tener configuración. El nombre admite caracteres ASCII alfanuméricos, `_` y `-`; el tiempo debe ser un entero positivo y `secure` un booleano real.

En desarrollo mediante HTTP local, `AUTH_REMEMBER_SECURE=bool:false` permite probar ese flujo. Los nombres con prefijos `__Host-` o `__Secure-` exigen `secure=True`. La [guía de sesiones](/es/authentication/session-authentication) muestra el formulario, la restauración y el logout.

## Configurar mediante .env

Con el archivo anterior, estos valores reproducen sus opciones predeterminadas:

```dotenv
AUTH_GUARD=session
AUTH_API_GUARD=token
AUTH_JWT_ENABLED=bool:false
AUTH_MODEL=app.models.user.User
AUTH_USERNAME=email
AUTH_SESSION_KEY=_auth_identifier
AUTH_REDIRECT_TO=/login
AUTH_HOME=/home
AUTH_TOKEN_TABLE=personal_access_tokens
AUTH_TOKEN_EXPIRATION=null
AUTH_TOKEN_SECRET_BYTES=int:40
AUTH_PASSWORD_RESET_EXPIRATION=int:60
AUTH_PASSWORD_RESET_THROTTLE=int:60
AUTH_PASSWORD_RESET_TABLE=password_reset_tokens
AUTH_REMEMBER_COOKIE=orionis_remember
AUTH_REMEMBER_LIFETIME=int:43200
AUTH_REMEMBER_SECURE=bool:true
```

Para limitar los nuevos tokens a una hora, cambia únicamente `AUTH_TOKEN_EXPIRATION=int:60`. Para desactivar la redirección de login, utiliza `AUTH_REDIRECT_TO=null`. Los prefijos `int:` y `bool:` y el literal `null` proporcionan los tipos requeridos; no escribas `"None"` como nombre de tabla o duración.

`Auth.guard(name=None)` devuelve un `IGuard` de `orionis.auth.contracts`. El guard seleccionado expone la propiedad `name`. `await guard.resolve(request)` devuelve `None` para un invitado o un `GuardResult` con `identity`, `guard` y los valores opcionales `abilities` y `credential_id`. El gestor registra sesión y `TokenGuard`, y añade `JwtGuard` únicamente cuando JWT está habilitado. Añadir un nombre a la configuración no registra otro guard.

En una acción HTTP resuelve el guard de esta petición. Usa la acción de sesión por separado para datos validados del formulario.

```python
from orionis.support.facades import Auth

async def resolve_request(request):
    guard = Auth.guard("token")
    return await guard.resolve(request)

async def sign_in(credentials):
    return await Auth.attempt(credentials)
```

### Comprobar qué valor se está utilizando

`AUTH_TOKEN_EXPIRATION=int:60` significa una duración PAT de **60 minutos**; `AUTH_JWT_ACCESS_TTL=int:300`, una duración access JWT de **300 segundos**. El prefijo expresa el tipo, no la unidad. `bool:false` produce un booleano falso y `null` produce `None`; una cadena como `str:false` sigue siendo texto y no sustituye una opción booleana.

Sigue el recorrido de una opción: `.env` → `Env.get(...)` → entidad (`Tokens`, `Jwt`, etc.) → configuración de arranque → servicio. La entidad valida tipos y rangos antes de usarla. El archivo de aplicación no necesita `cast()`: eso no convierte valores en tiempo de ejecución. Para leer una opción en código utiliza `app.config("auth.api_guard")` o la clave concreta que necesites; no imprimas toda la configuración, que puede contener datos de otros servicios.

Si el resultado no cambia, comprueba si el proceso sigue abierto, si `config/auth.py` tiene un valor fijo y si tu aplicación utiliza configuración compilada. Actualiza o invalida esa configuración con el flujo de [arranque y compilación](/es/getting-started/architecture-and-lifecycle) de tu proyecto y reinicia sus workers. Cambiar una instancia de `Jwt()` dentro de un controlador no sustituye el codec que ya arrancó.

## Usar otro proveedor de identidades

Los tres guards resuelven `IIdentityProvider` desde el contenedor. El framework registra `ModelIdentityProvider` de manera predeterminada. Para usar otra implementación, reemplaza explícitamente el registro de `IIdentityProvider` en un proveedor de servicios de tu aplicación antes de resolver los guards; una vinculación sin `override=True` no sustituye el registro existente. Implementa estos métodos asíncronos:

| Método | Resultado esperado |
| --- | --- |
| `retrieveById(identifier)` | Una identidad `IAuthenticatable` o `None` si no se encuentra. |
| `retrieveByCredentials(credentials)` | Busca la identidad por sus campos públicos de acceso y devuelve la identidad o `None`. |
| `validateCredentials(identity, credentials)` | Comprueba las credenciales recibidas y devuelve un `bool`. |
| `updateRememberToken(identity, expected, token)` | Para el acceso persistente, reemplaza el token almacenado de forma condicional e indica si se aplicó el cambio. `None` como reemplazo lo revoca. La implementación heredada devuelve `False`. |

En el proveedor predeterminado, un `auth.identity.model` incompatible o que no puede importarse produce `IdentityProviderException`. Pedir un nombre sin registrar a `Auth.guard(name)` produce `GuardNotFoundException`. Un nombre de token, capacidades o fechas no válidos pueden producir `TokenException`. Estas excepciones se exportan desde `orionis.auth`.

En una prueba del proveedor compara la búsqueda por credenciales con la búsqueda por identificador. Borra el token de sesión persistente solo si coincide con el valor almacenado anterior.

```python
async def check_provider(provider, credentials, previous_token):
    user = await provider.retrieveByCredentials(credentials)
    if user is None or not await provider.validateCredentials(user, credentials):
        return False
    stored = await provider.retrieveById(user.getAuthIdentifier())
    if stored is None:
        return False
    return await provider.updateRememberToken(stored, previous_token, None)
```

## Elegir el flujo de tu aplicación

- **Navegador:** registra rutas WEB, configura el modelo y su almacenamiento y utiliza [login de sesión](/es/authentication/session-authentication), con CSRF en los formularios.
- **API con tokens personales:** emite una credencial desde un flujo autorizado y exige [PAT Bearer](/es/authentication/personal-access-tokens).
- **API con JWT:** habilita el perfil, prepara las claves y usa [acceso breve y renovación](/es/authentication/jwt) en rutas con guard `jwt`.
- **Acceso a funcionalidades:** después de resolver la identidad, comprueba [roles y permisos](/es/authentication/authorization) o una [policy del recurso](/es/authentication/policies).

La configuración elige los colaboradores y sus parámetros; las restricciones se aplican con [middleware de acceso](/es/authentication/middleware) y las comprobaciones del controlador.
