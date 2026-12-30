---
title: "Introducción a la autenticación"
description: "Autentica usuarios con sesiones, tokens personales o JWT opcional y aplica middleware, roles, permisos y policies de Orionis."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Orionis separa la **autenticación**, que identifica al usuario de una petición, de la **autorización**, que decide si puede realizar una operación. Un usuario puede haber iniciado sesión y aun así no tener permiso para publicar, administrar cuentas o modificar un recurso ajeno.

La fachada `Auth` y los contratos del contenedor permiten acceder a ambos mecanismos desde controladores y servicios. La identidad pertenece al contexto de la petición; los servicios compartidos consultan ese contexto cuando se utilizan.

## Entender los términos antes de escribir código

Piensa en una biblioteca: presentar el carnet identifica a una persona; poder sacar un libro depende de sus permisos. En una aplicación, una credencial válida identifica al usuario y las comprobaciones de autorización deciden qué operaciones puede realizar.

| Término | Significado en esta guía |
| --- | --- |
| **Identidad** | El usuario que el framework recupera, normalmente un registro del modelo `User`. Un invitado no tiene identidad autenticada. |
| **Credencial** | La prueba que presenta el cliente: por ejemplo, una cookie de sesión o un token Bearer. No envíes la contraseña en cada petición API. |
| **Guard** | El componente que sabe comprobar un tipo de credencial y encontrar su identidad. `session`, `token` y `jwt` son nombres de guards. |
| **Sesión** | Estado guardado en el servidor. Después del login, el navegador conserva la cookie necesaria para recuperar esa sesión. |
| **PAT** | *Personal Access Token*: un secreto aleatorio cuyo digest se guarda en SQL. El servidor busca ese registro en cada autenticación y puede revocarlo. |
| **JWT** | *JSON Web Token*: un access token firmado que contiene datos verificables sobre un acceso breve. La firma protege su integridad; su contenido puede leerse. La renovación usa un secreto diferente llamado refresh token. |
| **Bearer** | Forma de enviar un token en `Authorization: Bearer ...`. Quien posee el secreto puede usarlo; ese formato de cabecera sirve tanto para PAT como para access JWT. |
| **Middleware** | Una comprobación que se ejecuta antes del controlador, como exigir login o un permiso. |
| **Permiso y rol** | Un permiso nombra una acción, como `reports.read`. Un rol reúne permisos, como `report_reader`. Ninguno se crea por escribir su nombre en una ruta. |
| **Ability o scope** | Un límite añadido a una credencial. Aunque el token incluya `reports.read`, su propietario también necesita ese permiso. |

**Autenticar** responde «¿quién hace la petición?». **Autorizar** responde «¿puede esa identidad hacer esto?». Resolver al usuario no protege una ruta por sí solo: debes exigir identidad y, si corresponde, autorización.

## Qué forma de autenticación elegir

| Necesidad | Mecanismo nativo | Primera guía |
| --- | --- | --- |
| Iniciar sesión desde un navegador y enviar formularios | Guard `session`, sesión HTTP y CSRF. | [Autenticación con sesiones](/es/authentication/session-authentication) |
| Llamar a una API con una credencial revocable almacenada | Guard `token` y token personal enviado como Bearer. | [Tokens personales (PAT)](/es/authentication/personal-access-tokens) |
| Utilizar access JWT de corta duración y renovación rotativa | Guard `jwt`, dependencia opcional y refresh persistido. | [JWT y refresh](/es/authentication/jwt) |
| Recuperar una cuenta o confirmar su correo | Broker de contraseñas y rutas de registro/verificación. | [Recuperación y verificación](/es/authentication/account-recovery) |

«Recordarme» amplía el flujo de login de sesión mediante una credencial persistente opcional. Las abilities de un token limitan su alcance; los roles, permisos y policies determinan la autorización de su propietario.

En `routes/api.py`, deja pública la comprobación de estado y selecciona el guard de token solo para la acción privada. Ambos controladores pertenecen a tu aplicación.

```python
Route.get("/api/status", status).public()
Route.get("/api/me", profile).authGuard("token")
```

## Consultar la identidad actual

Importa la fachada desde `orionis.support.facades`. `Auth.check()`, `guest()`, `user()`, `identifier()` y `context()` son operaciones síncronas.

Crea `app/http/controllers/auth_status_controller.py`:

```python
from orionis.http import JSONResponse, response
from orionis.support.facades import Auth


class AuthStatusController:
    """Expose the current request's authentication state."""

    async def show(self) -> JSONResponse:
        """
        Report identity metadata without disclosing credentials.

        Returns
        -------
        JSONResponse
            Authentication flags, identifier and selected guard.
        """
        return response.json({
            "authenticated": Auth.check(),
            "guest": Auth.guest(),
            "identifier": Auth.identifier(),
            "guard": Auth.context().guard,
        })
```

En `routes/api.py`, registrado en la configuración de rutas de la aplicación:

```python
from app.http.controllers.auth_status_controller import AuthStatusController
from orionis.support.facades import Route

Route.get("/authentication/status", [AuthStatusController, "show"])
```

En acciones distintas del controlador de sesión, pasa las credenciales validadas y comprueba permisos antes de devolver la cuenta. Usa la última acción solo en un POST protegido con CSRF.

```python
from orionis.support.facades import Auth

async def sign_in(email: str, password: str):
    return await Auth.attempt({"email": email, "password": password})

async def can_edit(member):
    if Auth.user() is None or not await Auth.can("users.update"):
        return False
    await Auth.authorizeResource("update", member)
    return True

async def sign_out():
    await Auth.logout()
```

### Probar la ruta paso a paso

1. Guarda ambos archivos anteriores. Si `routes/api.py` ya existe, añade la ruta a su contenido; no reemplaces sus otras rutas.
2. Comprueba que `bootstrap/app.py` registra `api="routes/api.py"` en la llamada existente a `app.withRouting(...)`. Si falta ese registro, el archivo no se carga como API.
3. Ejecuta `uv run orionis route:list` y busca `GET /authentication/status`. No se añade `/api` automáticamente al nombre.
4. Usa el servidor y origen actuales. Solo si ese proceso está detenido, la invocación siguiente ilustra un arranque local; conserva el comando y puerto habituales, sin abrir otra instancia:

```bash
uv run orionis serve
```

5. En otra terminal envía una petición sin credenciales. En PowerShell puedes usar `curl.exe` si `curl` apunta a otro comando:

```bash
curl --header "Accept: application/json" http://127.0.0.1:8000/authentication/status
```

Esta primera comprobación no necesita crear una cuenta: debe devolver `200` con el JSON de invitado que se muestra a continuación. Para ver una identidad autenticada, completa la emisión de [PAT](/es/authentication/personal-access-tokens) y envía su secreto completo en la cabecera `Authorization`. No pegues un refresh JWT en esa cabecera.

Con el guard API predeterminado `token` y sin credenciales, `GET /authentication/status` devuelve:

```json
{
  "authenticated": false,
  "guest": true,
  "identifier": null,
  "guard": "token"
}
```

Esta ruta permite invitados para mostrar el estado, sin marcarla `.public()`. En una API no pública, el kernel resuelve el guard indicado por `.authGuard(...)` o `auth.api_guard`, que usa PAT por defecto. Una credencial inválida puede rechazar la petición antes de llegar al controlador. Las rutas `.public()` omiten la resolución automática; una cookie de sesión pertenece al flujo WEB. Para exigir identidad añade el middleware correspondiente, como explica la [guía de middleware](/es/authentication/middleware).

`Auth.user()` devuelve el modelo autenticado o `None`. Expón únicamente los datos que la respuesta necesita. Para declarar la dependencia explícitamente, inyecta `IAuthManager` desde `orionis.auth.contracts.manager`; la guía de sesiones incluye ejemplos por constructor y por método.

Las operaciones que realizan trabajo asíncrono sí se esperan, por ejemplo `await Auth.attempt(credentials)`, `await Auth.logout()`, `await Auth.can("reports.read")` y `await Auth.authorizeResource("update", resource)`. Cada guía identifica la firma correspondiente.

## Autenticación y autorización en una ruta protegida

```mermaid
flowchart TD
    accTitle: Autenticación y autorización de una petición
    accDescr: Resolver la identidad precede a exigir autenticación y comprobar permisos o policies antes de ejecutar el controlador.
    A["Petición a un endpoint protegido"] --> B["Resolver credencial con el guard"]
    B --> C{"Existe identidad válida"}
    C -->|No| D["401 o redirección al login en WEB"]
    C -->|Sí| E["Comprobar permiso o policy requerida"]
    E --> F{"Está autorizada"}
    F -->|No| G["403"]
    F -->|Sí| H["Ejecutar la acción del controlador"]
    H --> I["Devolver la respuesta"]
```

Un **rol** agrupa permisos, por ejemplo `editor`. Un **permiso** expresa una capacidad como `reports.read`. Una **policy** evalúa una habilidad sobre una clase o un registro concreto, por ejemplo si el usuario es propietario de un documento.

La autenticación no concede permisos automáticamente. Una capacidad declarada en un token tampoco crea privilegios: cuando la credencial tiene abilities limitadas, el acceso debe cumplir tanto los permisos del usuario como los límites de esa credencial.

Los scopes de JWT son explícitos y siguen esa intersección. Revocar un refresh impide renovar su familia, pero un access JWT ya emitido puede seguir válido hasta su expiración más el margen de reloj. El guard vuelve a resolver la identidad; los middleware y las comprobaciones del controlador evalúan la autorización actual. No existe una lista de revocación de access JWT.

## Interpretar los primeros resultados

| Resultado | Qué significa | Qué revisar primero |
| --- | --- | --- |
| `200` y `guest: true` en la ruta de estado | La ruta funciona y permite invitados; no se ha resuelto una credencial válida. | Si esperabas login de navegador, recuerda que este ejemplo está en API y usa PAT por defecto. |
| `404` | No se ha encontrado esa URL y método. | Registro de `routes/api.py`, salida de `route:list`, prefijos y puerto del servidor. |
| `401` | La operación requiere autenticación o la comprobación JWT ha rechazado la credencial. | Guard seleccionado, cabecera Bearer completa, vigencia y estado de la cuenta. |
| `302` hacia `/login` | Una ruta WEB ha pedido sesión a un navegador invitado. | Iniciar sesión y conservar su cookie; no equivale a un error de permisos. |
| `403` | La comprobación de acceso ha denegado la operación. | Permiso del usuario, rol/policy y límite de abilities o scopes. No se soluciona repitiendo el mismo login. |
| `419` en un formulario WEB | Falta o no coincide la prueba CSRF de esa sesión. | Token del formulario y cookie de la misma sesión; conserva ambos en la petición. |

Un `401` se investiga empezando por la credencial; un `403`, por la autorización. La [guía de middleware](/es/authentication/middleware#diagnosticar-una-ruta-protegida) muestra cómo comprobar cada etapa. No expongas contraseñas, cookies ni tokens al añadir diagnósticos.

## Recorrido de la documentación

- [Configuración y guards](/es/authentication/configuration-and-guards): las opciones de `config/auth.py` y cómo se selecciona el mecanismo.
- [Autenticación con sesiones](/es/authentication/session-authentication): modelo, creación de cuentas, formularios, login, logout y «recordarme».
- [Tokens personales (PAT)](/es/authentication/personal-access-tokens): emitir, utilizar, consultar y revocar credenciales personales.
- [JWT y refresh](/es/authentication/jwt): habilitación opcional, claves, scopes, emisión, renovación y límites de revocación.
- [Middleware de acceso](/es/authentication/middleware): resolver identidad, exigir autenticación y restringir rutas o grupos.
- [Roles y permisos](/es/authentication/authorization): crear, asignar, comprobar, actualizar y revocar acceso.
- [Policies de recursos](/es/authentication/policies): registrar reglas y autorizar operaciones sobre objetos concretos.
- [Recuperación y verificación](/es/authentication/account-recovery): restablecimiento de contraseña y correo de verificación.

Las [sesiones HTTP](/es/sessions), el [hashing de contraseñas](/es/cryptography/hashing) y el [cifrado](/es/cryptography/encryption) tienen categorías propias en el menú. La documentación de [respuestas](/es/http/responses) y [excepciones HTTP](/es/http/exceptions) explica la presentación de resultados y errores de estos flujos.

## Preparar una aplicación

**Preparación condicional.** Revisa esta sección solo si a tu aplicación le falta alguno de los contratos o almacenes requeridos por el mecanismo elegido. Consultar la identidad o proteger una ruta existente no exige volver a migrar, sembrar cuentas o reconstruir su login.

Usa la aplicación HTTP y el proveedor de identidades actuales. Revisa su modelo de usuario, conexión configurada, rutas de login y bootstrap antes de añadir componentes de autenticación. Conserva el entorno y `APP_KEY`; no se necesita otro esqueleto ni reinstalar el core. Integra los concerns, migraciones o rutas que falten en el diseño actual, sin copiar un segundo modelo o flujo de login.

| Archivo o carpeta | Qué vas a preparar |
| --- | --- |
| `.env` y `config/database.py` | La conexión SQL donde viven el usuario y los permisos. |
| `database/schemas/`, `database/migrations/` | Las columnas y la creación de las tablas de tu aplicación. |
| `app/models/user.py` | El modelo que representa a cada usuario. |
| `config/auth.py`, si existe | El modelo utilizado y las opciones de los guards. Sin este archivo se aplican los valores del core. |
| `database/seeders/` | Las cuentas de demostración y las asignaciones de permisos que decidas insertar. |
| `bootstrap/app.py` | El registro de `routes/web.py` y `routes/api.py` mediante `app.withRouting(...)`. |
| `app/http/controllers/` y `routes/` | Las acciones y sus URLs; allí añadirás los ejemplos de estas guías. |

Utiliza la conexión SQL ya configurada para el proveedor de identidades; este recorrido no exige cambiarla a SQLite. Una migración crea o cambia tablas; un seeder inserta datos. Son pasos distintos.

Cuando falte un requisito, intégralo en este orden:

1. Revisa el modelo y la sección `auth` en [Configuración y guards](/es/authentication/configuration-and-guards). El archivo editable `config/auth.py` es opcional.
2. Solo para estructuras de identidad o negocio ausentes, aplica las [migraciones del proyecto](/es/database/migrations) para identidad y negocio, y ejecuta [`auth:migrate`](/es/database/commands#auth-migrate) para las tablas internas de autenticación y autorización. Después ejecuta los seeders que necesiten esas tablas.
3. Elige rutas WEB para login de navegador y rutas API para credenciales Bearer. Si optas por JWT, instala el extra, provisiona claves y prepara el almacenamiento como explica su guía.
4. Añade [middleware de acceso](/es/authentication/middleware) a las rutas privadas.
5. Asigna [roles y permisos](/es/authentication/authorization), o registra [policies](/es/authentication/policies) para decisiones sobre recursos.

El modelo habitual es `app.models.user.User`, con los concerns `Authenticatable` y `Authorizable`. La guía de sesiones muestra su definición completa, cómo crear una cuenta y cómo guardar su contraseña mediante la fachada `Hash`.

El core proporciona las tablas de roles, permisos, sus tres relaciones, tokens personales y recuperación de contraseñas. En una base nueva, ejecuta desde la raíz de la aplicación:

```bash
uv run orionis migrate
uv run orionis auth:migrate
uv run orionis seed
```

`auth:migrate` prepara siete tablas en la conexión SQL predeterminada y, para un emisor JWT habilitado, añade dos tablas de refresh en su conexión configurada. Respeta los nombres y prefijos configurados y conserva registros existentes, pero no actualiza la estructura de tablas ya creadas. El modelo de identidad, su migración y los seeders de negocio siguen en la aplicación. Preparar tablas no crea usuarios ni concede privilegios. Para proyectos existentes, consulta la [preparación del almacenamiento de autenticación](/es/database/migrations#authentication-storage) y la [guía JWT](/es/authentication/jwt).

En `bootstrap/app.py`, conserva los archivos de rutas existentes en el mismo registro. Completa la configuración antes de crear la aplicación.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```
