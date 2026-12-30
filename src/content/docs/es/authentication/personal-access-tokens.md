---
title: "Tokens personales"
description: "Emite credenciales Bearer, protege endpoints API y administra sus capacidades, vencimiento y revocación."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Un token personal permite autenticar clientes HTTP sin una sesión de navegador. El cliente envía el secreto completo en `Authorization: Bearer …`; el guard `token` busca su registro y resuelve a su propietario. Orionis utiliza tokens **opacos**, revocables y con vencimiento opcional: el valor no contiene un payload JWT ni necesita decodificarse. Para access tokens firmados y renovación rotativa utiliza el mecanismo opcional de [JWT](/es/authentication/jwt), con configuración y APIs propias.

El recorrido habitual es: iniciar sesión en la aplicación, emitir un token desde una operación autorizada, entregarlo una sola vez al cliente y utilizarlo en las rutas API protegidas. [Sesiones](/es/authentication/session-authentication), [guards](/es/authentication/configuration-and-guards) y [permisos](/es/authentication/authorization) explican las piezas que intervienen.

## Emitir un token desde el navegador

Integra estas acciones en el controlador de credenciales de tu aplicación. Utiliza una sesión autenticada existente, el CSRF de esa sesión y una identidad autorizada para `tokens.create`; ese permiso debe concederse según la política real del proyecto. No necesitas crear Ada, otro login ni otra base de datos. Si falta el almacén PAT o una cuenta de pruebas, consulta la preparación condicional del final. Conserva el origen, servidor y rutas de acceso existentes.

Este ejemplo permite emitir un token de lectura durante siete días. Crea `app/http/controllers/access_token_controller.py`:

```python
from orionis.http import JSONResponse, response
from orionis.support.facades import Auth, DateTime


class AccessTokenController:
    """Issue personal access tokens through an authorized browser operation."""

    async def store(self) -> JSONResponse:
        """
        Issue a seven-day token after authorizing the session identity.

        Returns
        -------
        JSONResponse
            One-time secret and public token metadata.
        """
        await Auth.authorize("tokens.create")

        issued = await Auth.createToken(
            "report-client",
            abilities=("reports.read",),
            expires_at=DateTime.now().add(days=7),
        )

        return response.json(
            {
                "token_type": "Bearer",
                "token": issued.plain_text,
                "metadata": issued.toDict(),
            },
            status_code=201,
            headers={"Cache-Control": "no-store"},
        )
```

Registra la emisión en `routes/web.py`:

```python
from app.http.controllers.access_token_controller import AccessTokenController
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Route

Route.post("/account/tokens", [AccessTokenController, "store"]).middleware(
    AuthenticateSessionMiddleware,
)
```

La ruta exige una sesión autenticada y conserva la protección CSRF del flujo WEB. La identidad debe tener `tokens.create` para emitir y `reports.read` para utilizar el endpoint de reportes del siguiente apartado. Son permisos de esta aplicación de ejemplo: debes asignarlos mediante el [registro de permisos](/es/authentication/authorization).

`Auth.createToken()` toma como propietario la identidad actual. Su argumento opcional `tokenable=` permite indicar otro objeto `IAuthorizable` desde código que ya haya autorizado esa operación; no comprueba por sí mismo si el solicitante puede administrar ese propietario. Una petición autenticada mediante PAT o JWT no puede emitir otro PAT mediante este método, incluso si proporciona `tokenable=`. La emisión requiere una operación autorizada; suministrar un propietario explícito no sustituye ese control.

| Argumento | Uso | Predeterminado |
| --- | --- | --- |
| `name` | Etiqueta obligatoria, no vacía, de hasta 255 caracteres. | Sin valor predeterminado. |
| `tokenable` | Propietario explícito que implementa `IAuthorizable`. | Identidad de la petición. |
| `abilities` | Colección de nombres que restringe la credencial. No acepta una cadena como colección. | `None`, sin restricción adicional. |
| `expires_at` | Fecha y hora explícita de vencimiento. | `None`, aplica `auth.tokens.expiration`. |

La colección admite como máximo 256 nombres no vacíos de hasta 255 caracteres cada uno; los duplicados se eliminan. No utilices `"*"` como comodín: las capacidades se comparan por nombre exacto.

### Qué recibe el cliente y qué queda almacenado

`NewAccessToken` contiene dos propiedades:

- `plain_text`: secreto que se entrega al cliente. Solo está disponible en el resultado de la emisión.
- `access_token`: entidad `AccessToken` inmutable con identificador, propietario, nombre, capacidades y fechas.

`issued.toDict()` devuelve `{"access_token": …}` con metadata; no incluye `plain_text`. La representación `repr()` también omite el secreto. Accede expresamente a `issued.plain_text` cuando lo entregues y evita registrarlo. No pases el objeto de emisión a un serializador genérico que inspeccione sus atributos: podría incluir `plain_text`.

El secreto se genera con `secrets.token_urlsafe(secret_bytes)`. Se envía completo: **no** tiene formato `id|secreto`. En la base de datos solo se guarda su digest SHA-256 de 64 caracteres, junto con `tokenable_type`, `tokenable_id`, `abilities`, `expires_at`, `expires_at_us`, `last_used_at`, `revoked_at` y las fechas de creación/actualización. No hay una operación para recuperar el secreto posteriormente.

## Consumirlo en una ruta API

Crea `app/http/controllers/token_report_controller.py`. Aquí se utiliza inyección por método: `IAuthManager` ofrece las mismas operaciones que la fachada `Auth`.

```python
from orionis.auth.contracts.manager import IAuthManager
from orionis.http import JSONResponse, response


class TokenReportController:
    """Serve reports and revoke the current personal access token."""

    async def index(self, auth: IAuthManager) -> JSONResponse:
        """
        Return reports after enforcing the effective permission.

        Parameters
        ----------
        auth : IAuthManager
            Authentication manager using the active request context.

        Returns
        -------
        JSONResponse
            Reports associated with the authenticated request.
        """
        await auth.authorize("reports.read")
        return response.json({
            "user_id": auth.identifier(),
            "reports": [{"id": 1, "title": "Monthly summary"}],
        })

    async def export(self, auth: IAuthManager) -> JSONResponse:
        """
        Require the export capability before returning export data.

        Parameters
        ----------
        auth : IAuthManager
            Authentication manager using the active request context.

        Returns
        -------
        JSONResponse
            Export data returned after effective authorization.
        """
        await auth.authorize("reports.export")
        return response.json({"export": "Monthly report data"})

    async def revoke(self, auth: IAuthManager) -> JSONResponse:
        """
        Revoke the personal access token used by the request.

        Parameters
        ----------
        auth : IAuthManager
            Authentication manager using the active request context.

        Returns
        -------
        JSONResponse
            Whether a previously unrevoked token was changed.
        """
        revoked = await auth.revokeCurrentToken()
        return response.json({"revoked": revoked})
```

En `routes/api.py`:

```python
from app.http.controllers.token_report_controller import TokenReportController
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.support.facades import Route

Route.group(
    prefix="/api",
    middleware=AuthenticateTokenMiddleware,
    routes=[
        Route.get(
            "/token-reports", [TokenReportController, "index"],
        ).authGuard("token"),
        Route.get(
            "/token-reports/export", [TokenReportController, "export"],
        ).authGuard("token"),
        Route.delete(
            "/current-token", [TokenReportController, "revoke"],
        ).authGuard("token"),
    ],
)
```

El prefijo se declara explícitamente en este ejemplo. Estar en `routes/api.py` selecciona el flujo API; no agrega por sí mismo `/api` a la URL.

### Emitir y utilizar la credencial paso a paso

1. Inicia sesión en `/login` con la cuenta local activa y abre `/home`. La llamada siguiente se ejecuta en la consola de desarrollo de esa página, en el mismo origen que Orionis. Utiliza la cookie de sesión existente y **el CSRF nuevo emitido después del login**, leído del formulario de logout del tutorial de sesiones.
2. Ejecuta el POST siguiente. Consulta `issuedResponse.status` y el panel Network: el éxito responde `201` e `issued.token` contiene el secreto entregado una sola vez. `issued.metadata.access_token.id` es su identificador de base de datos, utilizado para administración; no es el secreto Bearer.

```javascript
const csrf = document.querySelector('input[name="_csrf"]').value;
const issuedResponse = await fetch("/account/tokens", {
  method: "POST",
  credentials: "same-origin",
  headers: { Accept: "application/json", "X-CSRF-Token": csrf },
});
const issued = await issuedResponse.json();
```

Si el POST responde `401`, vuelve a iniciar sesión para obtener una sesión vigente. `403` indica que esa identidad carece de `tokens.create`; aplica el seeder y realiza otra petición. `419` indica ausencia o invalidez de la cookie de sesión o del CSRF actual. El servidor no acepta un PAT como sustituto de la sesión en esta ruta de emisión.

3. Copia `issued.token` en el marcador siguiente. Esta petición API necesita la credencial Bearer y no requiere sesión de navegador ni campo CSRF:

```bash
curl --header "Accept: application/json" \
     --header "Authorization: Bearer YOUR_PERSONAL_ACCESS_TOKEN" \
     http://localhost:8000/api/token-reports
```

Sustituye `YOUR_PERSONAL_ACCESS_TOKEN` por el valor recibido al emitirlo. El guard lee `request.bearerToken`; una cabecera ausente, vacía o duplicada no aporta una credencial utilizable. El esquema `Bearer` no distingue mayúsculas y minúsculas. Enviar `X-API-Key`, un parámetro de consulta o una cookie no activa este guard.

La llamada correcta responde `200` con `user_id` y `reports`. Consulta `/api/token-reports/export` con el **mismo** Bearer: responde `403`. Ada posee `reports.export` mediante `docs_pat_report_reader`, pero la credencial emitida contiene únicamente `reports.read`; no puede utilizar la exportación. Omitir el header, cambiar el secreto o presentar un valor revocado/expirado produce `401` en ambas rutas protegidas. Estas comprobaciones distinguen autenticación de autorización.

En una ruta API ordinaria, la resolución de identidad permite continuar a invitados. `.public()` selecciona otro perfil y omite la resolución automática; no lo añadas a estas rutas protegidas. `.authGuard("token")` selecciona PAT incluso si `AUTH_API_GUARD=jwt`. No existe detección automática que pruebe PAT y JWT sobre el mismo Bearer. `AuthenticateTokenMiddleware` es lo que exige un token válido antes de llegar al controlador. Sin autenticación responde `401`; con un token válido pero sin `reports.read`, `authorize()` produce `403`. Consulta [middleware de autenticación](/es/authentication/middleware).

En `routes/api.py`, deja pública la comprobación de estado y selecciona el guard de token solo para la acción privada. Ambos controladores pertenecen a tu aplicación.

```python
Route.get("/api/status", status).public()
Route.get("/api/me", profile).authGuard("token")
```

## Capacidades del token y permisos del propietario

Las capacidades **limitan** la autorización existente; no otorgan permisos al propietario. Para que `Auth.can("reports.read")` devuelva verdadero, la identidad necesita ese permiso y la credencial debe permitirlo.

| Capacidades emitidas | Efecto sobre `can()` |
| --- | --- |
| `None` | Conserva los permisos del propietario sin un filtro adicional. |
| `("reports.read",)` | Solo permite comprobar favorablemente ese permiso si el propietario ya lo tiene. |
| `()` | No permite ningún permiso. |

Un token de lectura sigue sin poder eliminar reportes aunque su propietario tenga `reports.delete`. Tampoco adquiere `reports.read` si el propietario carece de él.

Los roles siguen perteneciendo a la identidad: `hasRole()` puede indicar que tiene uno aunque el token esté restringido. Para exigir acceso con credenciales restringidas, utiliza permisos o [políticas](/es/authentication/policies); el middleware de roles rechaza esas credenciales para evitar saltarse el límite. Las políticas también tienen su propio control de capacidades, explicado en su guía.

Consulta la identidad del guard en la acción de API y reserva el cierre de sesión del navegador para la ruta web.

```python
from orionis.support.facades import Auth

async def may_read_reports():
    return await Auth.hasRole("auditor") and await Auth.can("reports.read")

async def sign_out_browser():
    await Auth.logout()
```

## Consultar y revocar los tokens propios

La API pública del repositorio no incluye un método de listado. Para mostrar metadata en una pantalla de cuenta, consulta las columnas públicas y limita siempre por **tipo e identificador del propietario**. El siguiente controlador utiliza inyección por constructor para el repositorio y por método para la aplicación/query builder.

Crea `app/http/controllers/account_token_controller.py`:

```python
from orionis.auth.contracts.token_repository import IAccessTokenRepository
from orionis.foundation.contracts.application import IApplication
from orionis.http import JSONResponse, response
from orionis.orm.contracts.query_builder import IQueryBuilder
from orionis.support.facades import Auth


class AccountTokenController:
    """Administer tokens belonging to the current session identity."""

    def __init__(self, tokens: IAccessTokenRepository) -> None:
        """
        Store the token repository used for authorized mutations.

        Parameters
        ----------
        tokens : IAccessTokenRepository
            Repository supplying personal access token operations.

        Returns
        -------
        None
            Store the injected repository.
        """
        self.tokens = tokens

    async def index(self, app: IApplication, db: IQueryBuilder) -> JSONResponse:
        """
        List public metadata for the current owner's tokens.

        Parameters
        ----------
        app : IApplication
            Application exposing the configured token table.
        db : IQueryBuilder
            Query builder on the token storage connection.

        Returns
        -------
        JSONResponse
            Token metadata scoped to the current owner.
        """
        owner = Auth.user()
        table = app.config("auth.tokens.table")
        rows = await (
            db.table(table)
            .select(
                "id", "name", "abilities", "expires_at", "last_used_at", "revoked_at",
            )
            .where("tokenable_type", owner.getAuthorizableType())
            .where("tokenable_id", str(owner.getAuthorizableId()))
            .orderBy("id", "desc")
            .get()
        )
        return response.json({"tokens": list(rows)})

    async def destroy(
        self,
        token_id: int,
        app: IApplication,
        db: IQueryBuilder,
    ) -> JSONResponse:
        """
        Revoke a token after checking its owner type and identifier.

        Parameters
        ----------
        token_id : int
            Token identifier requested by the account owner.
        app : IApplication
            Application exposing the configured token table.
        db : IQueryBuilder
            Query builder on the token storage connection.

        Returns
        -------
        JSONResponse
            Revocation result, or a missing-token response.
        """
        owner = Auth.user()
        owned = await (
            db.table(app.config("auth.tokens.table"))
            .where("id", token_id)
            .where("tokenable_type", owner.getAuthorizableType())
            .where("tokenable_id", str(owner.getAuthorizableId()))
            .exists()
        )
        if not owned:
            return response.json({"message": "Token not found"}, status_code=404)
        return response.json({"revoked": await self.tokens.revoke(token_id)})

    async def revokeAll(self) -> JSONResponse:
        """
        Revoke every previously unrevoked token owned by the session identity.

        Returns
        -------
        JSONResponse
            Number of token rows marked as revoked.
        """
        count = await self.tokens.revokeAll(Auth.user())
        return response.json({"revoked_count": count})
```

Este ejemplo presupone el modelo `User` con `Authorizable` y el mismo repositorio/conexión configurado para los tokens. `abilities` aparece como JSON almacenado o `None` en esta consulta directa; no es una entidad `AccessToken`. No selecciones ni expongas la columna `token`, que contiene el digest.

Añade las rutas a `routes/web.py`:

```python
from app.http.controllers.account_token_controller import AccountTokenController
from orionis.auth.middleware import AuthenticateSessionMiddleware
from orionis.support.facades import Route

Route.group(
    prefix="/account/tokens",
    middleware=AuthenticateSessionMiddleware,
    routes=[
        Route.get("", [AccountTokenController, "index"]),
        Route.delete("/{token_id:int}", [AccountTokenController, "destroy"]),
        Route.post("/revoke-all", [AccountTokenController, "revokeAll"]),
    ],
)
```

Las operaciones de escritura mantienen CSRF. No basta con recibir un `token_id` y llamar a `revoke()`: el repositorio no autoriza al solicitante ni comprueba la propiedad por él.

### Probar la administración desde la misma sesión de navegador

Tras añadir estas rutas de cuenta, conserva la sesión iniciada en `/home`. Este GET necesita la sesión del navegador y devuelve `200` con los metadatos públicos de **ese propietario únicamente**, incluido el token recién emitido:

```javascript
const listResponse = await fetch("/account/tokens", {
  credentials: "same-origin",
  headers: { Accept: "application/json" },
});
const listing = await listResponse.json();
```

Utiliza `issued.metadata.access_token.id` de la emisión correcta. Continúa en la misma consola y revoca esa credencial con el CSRF actual:

```javascript
const tokenId = issued.metadata.access_token.id;
const revokeResponse = await fetch(`/account/tokens/${tokenId}`, {
  method: "DELETE",
  credentials: "same-origin",
  headers: { Accept: "application/json", "X-CSRF-Token": csrf },
});
const revoked = await revokeResponse.json();
```

La primera revocación responde `200` con `{"revoked": true}`; una segunda devuelve `false`. Un identificador inexistente o de otro propietario responde `404`. La fila de metadatos sigue apareciendo con `revoked_at`. Repite el GET API anterior con su secreto: ahora responde `401`, mientras la sesión del navegador sigue iniciada.

Para revocar todos los PAT del propietario actual, envía `POST /account/tokens/revoke-all` con **la misma sesión y el header CSRF**; el JSON incluye `revoked_count`. El conteo corresponde a filas recién marcadas como revocadas, no a las revocadas previamente. Esta operación no cierra la sesión del navegador, revoca PAT de otros propietarios ni revoca familias de refresh JWT. Emite otro token mediante el POST autorizado si deseas seguir probando la API.

### Revocar la credencial que está haciendo la petición

`await Auth.revokeCurrentToken()` revoca el PAT del contexto actual. Devuelve el booleano del repositorio y sustituye el contexto por uno invitado aunque una revocación simultánea ya haya cambiado la fila. Sin credencial devuelve `False`. Si la credencial corresponde a JWT, produce `AuthException`: esta API revoca únicamente PAT. Tras revocarlo, la siguiente petición con ese secreto recibe `401` en una ruta protegida.

```bash
curl --request DELETE \
     --header "Accept: application/json" \
     --header "Authorization: Bearer YOUR_PERSONAL_ACCESS_TOKEN" \
     http://localhost:8000/api/current-token
```

`Auth.logout()` pertenece al acceso de sesión y no sustituye la revocación de un token personal.

## Vencimiento y mantenimiento

| Configuración / entorno | Predeterminado | Significado |
| --- | --- | --- |
| `tokens.table` / `AUTH_TOKEN_TABLE` | `personal_access_tokens` | Tabla de credenciales. |
| `tokens.expiration` / `AUTH_TOKEN_EXPIRATION` | `None` | Duración en minutos; `None` no fija vencimiento automático. |
| `tokens.secret_bytes` / `AUTH_TOKEN_SECRET_BYTES` | `40` | Bytes aleatorios antes de codificación; admite entre 32 y 128. |

Una fecha `expires_at` explícita prevalece sobre la duración configurada. Pasar `None` aplica esa duración. Para emitir credenciales sin vencimiento automático, configura `expiration=None`. Una fecha con desplazamiento identifica un instante preciso. Una fecha sin desplazamiento usa `app.timezone`.

El repositorio guarda `created_at`, `updated_at`, `last_used_at`, `revoked_at` y `expires_at` en la zona de `config/app.py`. Para comprobar el vencimiento usa además `expires_at_us`, el instante exacto en microsegundos Unix. Así distingue las dos ocurrencias de una hora local repetida incluso en columnas SQL sin desplazamiento. Un token sin vencimiento guarda `NULL` en ambas columnas de expiración.

`auth:migrate` crea las tablas nuevas con `expires_at_us` de tipo `BIGINT` anulable. No añade la columna a una tabla existente: prepara la actualización mediante una migración de aplicación y verifica el esquema efectivo antes de desplegar.

`IAccessTokenRepository` expone estas operaciones asíncronas:

| Método | Resultado |
| --- | --- |
| `create(owner, name, *, abilities=None, expires_at=None)` | `NewAccessToken` con secreto y metadata. |
| `findByPlainText(secret)` | `AccessToken` o `None` si no existe, está revocado o ha vencido. |
| `touch(token_id)` | `bool`; actualiza `last_used_at` únicamente si sigue sin revocar y vigente. |
| `revoke(token_id)` | `bool`; marca `revoked_at` sin eliminar la fila. |
| `revokeAll(owner)` | Cantidad de filas no revocadas que se marcan como revocadas. |
| `purgeExpired()` | Cantidad de filas eliminadas por vencimiento o revocación. |

El guard consulta el repositorio mediante su búsqueda combinada o `findByPlainText()`, comprueba el tipo e identificador del propietario y confirma la vigencia con `touch()` antes de publicar su identidad. No necesitas actualizar `last_used_at` en cada controlador.

Puedes inyectar el repositorio en un servicio de mantenimiento:

```python
from orionis.auth.contracts.token_repository import IAccessTokenRepository


class TokenMaintenance:
    """Remove expired and revoked personal access tokens."""

    def __init__(self, tokens: IAccessTokenRepository) -> None:
        """
        Store the token repository used for physical cleanup.

        Parameters
        ----------
        tokens : IAccessTokenRepository
            Repository supplying personal access token operations.

        Returns
        -------
        None
            Store the injected repository.
        """
        self.tokens = tokens

    async def purge(self) -> int:
        """
        Delete expired and revoked token rows.

        Returns
        -------
        int
            Number of deleted rows.
        """
        return await self.tokens.purgeExpired()
```

La limpieza física requiere que tu aplicación invoque ese servicio desde su tarea de mantenimiento; el guard ya rechaza tokens vencidos o revocados sin esperar a esa limpieza.

Al desactivar una cuenta o cambiar sus credenciales fuera del flujo de recuperación, decide explícitamente qué tokens revocar. El guard de tokens rechaza al propietario ausente y al propietario cuyo atributo `active` exista y tenga un valor distinto de `True`. Aplica esta condición antes de actualizar `last_used_at`. Si el atributo está ausente, el propietario supera esta comprobación de estado. Desactivar la cuenta conserva la fila del token. La [recuperación de contraseña](/es/authentication/account-recovery) sí revoca los tokens del propietario durante su transacción.

En una prueba aislada del repositorio crea un token para una cuenta de prueba. Mantén el secreto en memoria. Confirma la validez antes de actualizar la fecha del último uso.

```python
async def issue_reader(tokens, owner):
    return await tokens.create(owner, "reader", abilities=("reports.read",))

async def check_lookup(tokens, identities, plain_text):
    record = await tokens.findByPlainText(plain_text)
    if record is None:
        return False
    owner = await identities.retrieveById(record.tokenable_id)
    return owner is not None and await tokens.touch(record.id)
```

<a id="token-lookup-performance"></a>

## Consulta nativa de tokens

El repositorio nativo de tokens y el provider de identidad basado en modelos pueden recuperar token y propietario mediante un SELECT con JOIN cuando comparten una conexión nativa, usan claves enteras o de texto admitidas y mantienen una consulta de scopes sencilla. El guard conserva la actualización condicional final de `last_used_at` después de resolver la identidad, comprobando de nuevo revocación y expiración. Esa ruta de token/propietario utiliza dos sentencias en lugar de tres; las relaciones anticipadas pueden ejecutar consultas adicionales.

Al extender la búsqueda de tokens, el guard reconoce el hook asíncrono opcional `findWithIdentity(plain_text, identities)`. Devuelve `(access_token, identity)` para una coincidencia, `None` para rechazar esa credencial o `NotImplemented` para usar `findByPlainText()` y después `retrieveById()`. El guard comprueba la identidad devuelta y confirma la validez del token antes de establecer el contexto de la petición.

Los metadatos del token se validan antes de los eventos de identidad. Se mantienen filtros globales, hidratación, eventos `retrieved` y relaciones anticipadas; no se cachean decisiones de autenticación. Providers o repositorios personalizados, conexiones separadas, claves UUID y consultas complejas utilizan consultas separadas para el token y la identidad.

Con el repositorio nativo resuelve juntos el token y su propietario en la misma prueba.

```python
pair = await tokens.findWithIdentity(plain_text, identities)
if pair is not None:
    access_token, identity = pair
    assert str(identity.getAuthIdentifier()) == str(access_token.tokenable_id)
```

## Preparar la identidad y la base de datos

**Requisitos condicionales y matriz opcional.** El controlador principal utiliza la sesión, cuenta autorizada y almacenamiento PAT de tu aplicación. Prepara aquí solo lo que falte; el seeder de Ada reproduce una matriz concreta y no es un requisito general para emitir PAT.

El modelo configurado en `auth.identity.model` debe implementar `IAuthenticatable` y `IAuthorizable`. En un modelo ORM se consigue con los mixins `Authenticatable` y `Authorizable` de `orionis.auth`; el modelo `User` predeterminado ya los incluye. El token conserva tanto el identificador como el tipo del propietario, derivado de `getAuthorizableType()`.

Prepara los tokens con `auth:migrate` después de configurar la conexión SQL predeterminada y `auth.tokens.table` (`AUTH_TOKEN_TABLE`, predeterminado `personal_access_tokens`). Ejecuta el CLI del entorno de la aplicación desde la raíz del proyecto:

```bash
uv run orionis auth:migrate
```

El comando prepara también roles, permisos, sus tres relaciones y recuperación de contraseñas. Crea las tablas faltantes desde las definiciones de Orionis, respetando el prefijo SQL y los nombres configurados en `auth.tokens.table` y `auth.passwords.table`. Ambos nombres deben ser distintos entre sí y de las tablas de autorización, sin distinguir mayúsculas.

Exige restricciones de unicidad efectivas, no admite `--database` y conserva los tokens existentes al repetirlo. No importa migraciones de aplicación ni registra historial. Cambiar la tabla configurada no traslada tokens existentes ni modifica esquemas incompatibles. Los usuarios y su migración, las capacidades del negocio y sus seeders siguen en la aplicación; prepara solo el almacenamiento ausente y revisa por separado las migraciones o seeders de aplicación. Consulta [almacenamiento interno y proyectos existentes](/es/database/migrations#authentication-storage).

### Completar los requisitos de sesión y permisos

Usa tu sesión WEB autenticada actual y una cuenta propia autorizada para emitir credenciales. La [referencia de sesión](/es/authentication/session-authentication) solo es necesaria si a la aplicación le falta un flujo de acceso. La preparación opcional de Ada da datos exactos para la matriz de comprobación de esta guía, no una cuenta requerida por PAT.

El ejemplo siguiente llama también a `Auth.authorize("tokens.create")`. Define ese permiso antes de probar el endpoint: es una capacidad de la aplicación, no un registro que el framework inserte automáticamente. Guarda `database/seeders/s20261215000002_pat_access.py`, con una secuencia libre posterior al seeder de cuenta:

```python
from app.models.user import User
from orionis.auth.authorization.registrar import PermissionRegistrar
from orionis.database import Seeder
from orionis.support.facades import DB, DateTime


class PatAccessSeeder(Seeder):
    """Grant the local account a reporting role and token issuance permission."""

    def __init__(self, registrar: PermissionRegistrar) -> None:
        """
        Retain the registrar used to persist access assignments.

        Parameters
        ----------
        registrar : PermissionRegistrar
            Service managing role and permission relationships.

        Returns
        -------
        None
            Store the access registrar.
        """
        self.registrar = registrar

    async def run(self) -> None:
        """
        Assign reporting capabilities after locating the active local account.

        Returns
        -------
        None
            Persist the role and direct permission assignments.

        Raises
        ------
        ValueError
            If the prerequisite active account has not been prepared.
        """
        member = await User.where("email", "ada@example.com").first()
        if member is None or member.active is not True:
            message = "Prepare the active session demonstration account first."
            raise ValueError(message)
        role = "docs_pat_report_reader"
        if await DB.table("roles").where("name", role).exists():
            message = "Choose an unused PAT demonstration role name."
            raise ValueError(message)
        now = DateTime.now()
        await DB.table("roles").insert(
            {
                "name": role,
                "created_at": now,
                "updated_at": now,
            },
        )
        await self.registrar.grantToRole(
            "docs_pat_report_reader",
            "reports.read",
            "reports.export",
        )
        await self.registrar.assignRole(member, "docs_pat_report_reader")
        await self.registrar.givePermissionTo(member, "tokens.create")
```

Ejecuta este seeder mediante `uv run orionis seed` sobre la conexión de identidades/autorización, después de revisar los archivos pendientes. `SeederRunner` aporta su transacción; un error revierte el trabajo SQL de este seeder. El INSERT del rol es deliberadamente estricto: su restricción UNIQUE rechaza una colisión posterior a la comprobación en lugar de añadir permisos a un rol creado por otro proceso. No se adoptan cuentas de negocio ni membresías ajenas.


Solo si eliges esta matriz opcional, revisa todos los seeders pendientes y comprueba que sus tablas de identidad/autorización ya existan antes de ejecutar `uv run orionis seed`; no repitas migraciones únicamente para este ejemplo. El seeder crea su rol reservado `docs_pat_report_reader`, añade `reports.read` y `reports.export` a ese rol, se lo asigna a Ada y concede `tokens.create` directamente. No sustituye la contraseña de la cuenta. Así se separa el derecho de emitir credenciales de los derechos de consulta que estas podrán utilizar después. [Roles y permisos](/es/authentication/authorization#crear-roles-y-conceder-permisos) explica asignaciones directas, permisos heredados de roles y revocación.

Integra cada acción y ruta en sus archivos existentes. Si falta el archivo WEB o API, regístralo en la llamada actual a `app.withRouting(...)` antes de `app.create()`, conservando los demás registros. Mantén el login y página privada actuales. Si cambió bootstrap, recarga el servidor mediante el flujo normal; usa su origen actual, sin arrancar otra instancia ni imponer el puerto del ejemplo.

Estas concesiones modifican deliberadamente la cuenta creada en el [tutorial de sesión](/es/authentication/session-authentication#local-account). Confirma que es tu cuenta de ejercicio antes de ejecutar el seeder; si no, cambia la dirección de forma coherente. Esta guía tiene roles propios y rechaza una reserva ya existente, por lo que no amplía el rol de otra guía.

En `bootstrap/app.py`, conserva los archivos de rutas existentes en el mismo registro. Completa la configuración antes de crear la aplicación.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```
