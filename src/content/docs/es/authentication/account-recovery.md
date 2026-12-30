---
title: "Recuperación y verificación de cuentas"
description: "Configura las rutas de recuperación, restablece contraseñas con PasswordBroker y verifica el correo de las cuentas."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


La recuperación permite cambiar una contraseña cuando el usuario ya no puede iniciar sesión. La verificación de correo confirma el acceso a la dirección de una cuenta antes de activarla. Son flujos distintos: un enlace de recuperación no es un token personal de API y verificar el correo no inicia una sesión automáticamente.

Orionis incluye rutas, controladores, schemas y plantillas para estos recorridos. Puedes utilizar esa integración o inyectar `PasswordBroker` en tus propios controladores. El acceso persistente mediante una cookie se explica en [autenticación de navegador](/es/authentication/session-authentication).

## Utilizar PasswordBroker en tu propio controlador

Integra el broker en tu controlador de recuperación actual. Conserva el modelo, almacén de recuperación, mailer, formularios, origen y sesión/CSRF de tu aplicación. Si ya tienes páginas equivalentes, adapta las URLs y nombres de vistas del módulo a ellas; no sustituyas tu login por `Route.auth()`. El conjunto integrado de páginas se explica después como alternativa cuando falte ese flujo. Usa únicamente una cuenta de pruebas propia para verificar un cambio de contraseña.

El contenedor puede construir `PasswordBroker` e inyectarlo por constructor o método. Sus tres operaciones son asíncronas:

| Método | Resultado y propósito |
| --- | --- |
| `issue(email)` | `(identity, plain_token)` si emite; `None` si la identidad no existe o aún está en el intervalo de espera. No envía correo por sí mismo. |
| `valid(email, token)` | `bool`; comprueba el enlace sin consumirlo. |
| `reset(email, token, password)` | Identidad si confirma el cambio; `None` si no puede consumir un token válido y actual. Hash y persistencia se realizan dentro del servicio. |

El siguiente controlador es una alternativa JSON para aplicaciones que conservan las páginas de `Route.auth()` y necesitan solicitar enlaces o completar el cambio desde JavaScript. Crea `app/http/controllers/account_recovery_controller.py`:

```python
from urllib.parse import urlencode

from orionis.auth.passwords.broker import PasswordBroker
from orionis.background.task import BackgroundTask
from orionis.http import JSONResponse, Request, response
from orionis.http.default.schemas.forgot_password import ForgotPasswordSchema
from orionis.http.default.schemas.reset_password import ResetPasswordSchema
from orionis.mail.entities.content import Content
from orionis.support.facades import Mail

_MAX_EMAIL_LENGTH = 255
_RESET_TOKEN_LENGTH = 43


class AccountRecoveryController:
    """Handle password recovery through JSON responses."""

    def __init__(self, broker: PasswordBroker) -> None:
        """
        Initialize the controller with its injected collaborator.

        Parameters
        ----------
        broker : PasswordBroker
            Password-reset service supplied by the container.

        Returns
        -------
        None
            Store the injected collaborator for subsequent actions.
        """
        self.broker = broker

    async def requestLink(
        self,
        payload: ForgotPasswordSchema,
        request: Request,
    ) -> JSONResponse:
        """
        Prepare a uniform receipt and defer private link delivery.

        Parameters
        ----------
        payload : ForgotPasswordSchema
            Validated credentials or recovery data supplied by the client.
        request : Request
            Current HTTP request and its query or trusted origin data.

        Returns
        -------
        JSONResponse
            Uniform acceptance response with an attached background task.
        """
        return response.json(
            {"message": "If an account matches, a reset link will be sent."},
            status_code=202,
            headers={"Cache-Control": "no-store"},
            background=BackgroundTask(self.sendLink, payload.email, request.baseUrl),
        )

    async def sendLink(self, email: str, base_url: str) -> None:
        """
        Deliver a newly issued reset link to its account owner.

        Parameters
        ----------
        email : str
            Validated email address supplied by the application.
        base_url : str
            Application origin used to construct the private reset link.

        Returns
        -------
        None
            Send the private link when issuance succeeds.
        """
        issued = await self.broker.issue(email)
        if issued is None:
            return
        user, token = issued
        reset_url = base_url.rstrip("/") + "/reset-password?" + urlencode({
            "email": user.email,
            "token": token,
        })
        await Mail.to(user.email).subject("Reset your password").send(
            Content(
                view="emails.reset-password",
                data={
                    "user_name": getattr(user, "name", ""),
                    "reset_url": reset_url,
                    "expires_minutes": self.broker.settings.expiration,
                },
            ),
        )

    async def check(
        self,
        request: Request,
        broker: PasswordBroker,
    ) -> JSONResponse:
        """
        Report whether a reset proof is currently usable.

        Parameters
        ----------
        request : Request
            Current HTTP request and its query or trusted origin data.
        broker : PasswordBroker
            Password-reset service supplied by the container.

        Returns
        -------
        JSONResponse
            JSON reporting the current validity of the supplied proof.
        """
        email = request.queryParams.get("email", "")
        token = request.queryParams.get("token", "")
        valid = (
            isinstance(email, str)
            and len(email) <= _MAX_EMAIL_LENGTH
            and isinstance(token, str)
            and len(token) == _RESET_TOKEN_LENGTH
            and await broker.valid(email, token)
        )
        return response.json(
            {"valid": valid},
            headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
        )

    async def reset(self, payload: ResetPasswordSchema) -> JSONResponse:
        """
        Consume a reset proof and store the validated password.

        Parameters
        ----------
        payload : ResetPasswordSchema
            Validated credentials or recovery data supplied by the client.

        Returns
        -------
        JSONResponse
            Success message or a generic rejection for an unusable proof.
        """
        user = await self.broker.reset(payload.email, payload.token, payload.password)
        if user is None:
            return response.json(
                {"message": "Invalid or expired reset link"},
                status_code=400,
                headers={"Cache-Control": "no-store"},
            )
        return response.json(
            {"message": "Password updated. Sign in with your new password."},
            headers={"Cache-Control": "no-store"},
        )
```

Añade estas rutas a `routes/web.py`, junto al helper que proporciona las páginas HTML:

```python
from app.http.controllers.account_recovery_controller import AccountRecoveryController
from orionis.auth.middleware import GuestMiddleware
from orionis.support.facades import Route

Route.group(
    prefix="/account/password",
    middleware=GuestMiddleware,
    routes=[
        Route.post("/requests", [AccountRecoveryController, "requestLink"]),
        Route.get("/valid", [AccountRecoveryController, "check"]),
        Route.post("/reset", [AccountRecoveryController, "reset"]),
    ],
)
```

Estas rutas siguen perteneciendo a WEB y conservan CSRF en los POST. Un cliente JavaScript debe enviar `Accept: application/json` y el token CSRF del formulario, por ejemplo en `X-CSRF-Token`. La inyección de `ForgotPasswordSchema` y `ResetPasswordSchema` valida el payload antes de ejecutar sus acciones; consulta [validación](/es/validation) y [request](/es/http/requests).

Para completar el cambio, el payload contiene:

```json
{
  "email": "ada@example.com",
  "token": "REPLACE_WITH_THE_43_CHARACTER_RESET_TOKEN",
  "password": "NewPassword123!",
  "password_confirmation": "NewPassword123!"
}
```

Sustituye `token` por el secreto del enlace; el texto del ejemplo es un marcador y no un token válido. El schema exige exactamente 43 caracteres URL-safe, una contraseña de 8 a 1024 caracteres con mayúscula, minúscula y número, y una confirmación coincidente. El broker recibe una contraseña ya validada: no aplica esas reglas por sí mismo.

Esta alternativa devuelve JSON y utiliza el mismo broker; no incluye por sí misma el correo de confirmación posterior al cambio que envía el controlador predeterminado.

En el servicio de recuperación, normaliza el correo y calcula el hash de la nueva contraseña solo después de validar el restablecimiento. Un inicio de sesión posterior es una acción aparte.

```python
from orionis.support.facades import Auth, Hash

async def reset_fields(user, email: str, new_password: str):
    return user.getAuthIdentifier(), email.strip().lower(), await Hash.make(new_password)

async def sign_in_verified_user(user):
    await Auth.login(user)
```

### Llamar a la alternativa JSON desde una página invitada

Conserva `Route.auth()` para las páginas HTML y añade el controlador y rutas propios anteriores. Abre `/forgot-password` como invitado y utiliza su consola de desarrollo en el origen de la aplicación. El formulario aporta la sesión y el CSRF necesarios para estos endpoints POST de tipo WEB:

```javascript
const recoveryCsrf = document.querySelector('input[name="_csrf"]').value;
const receiptResponse = await fetch("/account/password/requests", {
  method: "POST",
  credentials: "same-origin",
  headers: {
    Accept: "application/json",
    "Content-Type": "application/json",
    "X-CSRF-Token": recoveryCsrf,
  },
  body: JSON.stringify({ email: "ada@example.com" }),
});
const receipt = await receiptResponse.json();
```

La aceptación devuelve `202` con el mensaje uniforme. Inspecciona el `.eml` nuevo y abre su URL de restablecimiento. En la consola de esa página `/reset-password`, toma el correo y el token de la URL y el CSRF de su formulario:

```javascript
const resetParams = new URL(window.location.href).searchParams;
const resetCsrf = document.querySelector('input[name="_csrf"]').value;
const resetResponse = await fetch("/account/password/reset", {
  method: "POST",
  credentials: "same-origin",
  headers: {
    Accept: "application/json",
    "Content-Type": "application/json",
    "X-CSRF-Token": resetCsrf,
  },
  body: JSON.stringify({
    email: resetParams.get("email"),
    token: resetParams.get("token"),
    password: "ChangedLocalPassword123!",
    password_confirmation: "ChangedLocalPassword123!",
  }),
});
const resetResult = await resetResponse.json();
```

| Operación | Resultado |
| --- | --- |
| `POST /account/password/requests` con correo válido y CSRF | `202`, exista o no la cuenta; la emisión/entrega puede estar limitada por throttle. |
| `GET /account/password/valid?email=…&token=…` | `200` con `{"valid": true}` o `false`; no consume el secreto. Codifica ambos valores en la URL. |
| Restablecimiento con prueba válida sin consumir y contraseñas fuertes coincidentes | `200`; inicia sesión después en `/login` por separado. |
| Restablecimiento con prueba de formato correcto pero expirada, consumida o manipulada | `400` con el mensaje genérico de enlace inválido. |
| Formato de correo/token inválido, contraseña débil o confirmación distinta | `422` antes de ejecutar la acción cuando se solicita JSON. |
| Prueba de sesión/CSRF ausente o inválida | `419` antes de ejecutar la acción. |

No solicites otra recuperación solo para obtener un token que pegar en este ejemplo: utiliza el enlace ya emitido o espera el intervalo de throttle configurado. Este reset JSON no envía una notificación posterior al cambio; incorpora la entrega de tu aplicación después de un restablecimiento correcto si la necesitas.

### Cómo protege y consume los enlaces

El secreto de recuperación utiliza `secrets.token_urlsafe(32)`, que produce 43 caracteres. Solo se persiste su digest SHA-256. El registro también contiene el identificador de la identidad y una huella de la contraseña almacenada: cambiar la contraseña invalida un enlace emitido anteriormente.

`valid()` no reserva un token; otra petición puede consumirlo después. `reset()` vuelve a comprobarlo, genera el hash antes de abrir la transacción y utiliza escrituras condicionales dentro de ella para:

1. Marcar el token como consumido, dejando `token=None` en su fila.
2. Actualizar la contraseña únicamente si la identidad y el hash previo todavía coinciden.
3. Limpiar `remember_token` cuando el modelo incluye esa columna.
4. Revocar sus tokens personales si implementa `IAuthorizable`.
5. Revocar sus familias refresh del perfil JWT si implementa `IAuthorizable` y hay un emisor JWT habilitado y configurado.

Si no puede actualizar esa identidad, la transacción no confirma el consumo. Un token consumido, vencido, sustituido, alterado o asociado a otra contraseña no permite volver a cambiarla.

Las sesiones anteriores que guardaron la huella de la contraseña dejan de resolver la identidad en su siguiente petición, porque el hash ya cambió. El broker no recorre ni elimina físicamente todos los registros del almacén de sesiones. El cambio tampoco crea una nueva sesión: el usuario inicia sesión de nuevo. Revocar familias refresh no invalida de inmediato los JWT de acceso ya emitidos: pueden seguir aceptándose hasta su expiración más leeway, sujeto a las demás comprobaciones de identidad. Consulta [JWT y renovación](/es/authentication/jwt).

## Preparar la aplicación

Revisa esta preparación solo si falta un almacén, contrato o plantilla necesario para el flujo elegido. Una aplicación que ya recupera cuentas no necesita volver a migrar ni sembrar una cuenta para usar el broker.

Configura la conexión de base de datos, el modelo de identidad en la sección `auth` y el servicio de [correo](/es/mail). La recuperación, el registro y la verificación resuelven `auth.identity.model`; el valor predeterminado es `app.models.user.User`. La configuración editable `config/auth.py` es opcional, como explica [configuración y guards](/es/authentication/configuration-and-guards).

La tabla `users` y su migración pertenecen a la aplicación. `auth:migrate` prepara la tabla de recuperación definida por el core mediante `auth.passwords.table` (`AUTH_PASSWORD_RESET_TABLE`, predeterminado `password_reset_tokens`), además de tokens personales y autorización. La recuperación guarda un registro por dirección de correo, con digest del token, identificador del usuario, huella de su contraseña y fecha de emisión.

En una base nueva, aplica las migraciones de aplicación y prepara el almacenamiento interno desde la raíz del proyecto:

```bash
uv run orionis migrate
uv run orionis auth:migrate
```

`auth:migrate` prepara esas tablas en la conexión SQL predeterminada con su prefijo, conserva los registros existentes y no modifica el historial de migraciones. Un emisor JWT habilitado también prepara sus tablas de refresh en la conexión JWT; consulta [JWT y refresh](/es/authentication/jwt). Los nombres configurados de recuperación y tokens personales deben ser distintos entre sí y de las tablas de autorización, sin distinguir mayúsculas. Ejecuta los seeders de la aplicación después de preparar las tablas. Para bases existentes, consulta la [preparación del almacenamiento de autenticación](/es/database/migrations#authentication-storage). Registrar rutas no crea una cuenta ni configura la entrega de correo.

<a id="local-mail"></a>

### Configurar el correo local antes de probar un enlace

Comprueba la recuperación con una cuenta existente que controles y un buzón autorizado. No necesitas crear Ada; su [seeder opcional](/es/authentication/session-authentication#local-account) solo aporta una identidad sintética si no tienes una apropiada. Conserva el `APP_KEY`: los enlaces de verificación dependen de él. Una dirección desconocida recibe intencionadamente el mismo comprobante público.

Utiliza el mailer y remitente actuales. No cambies la configuración global de entrega para probar recuperación. Usa solo una cuenta de prueba autorizada y un buzón que controles. Si el mailer actual es `file`, inspecciona el `.eml` en su ruta configurada; si es SMTP, revisa ese buzón controlado. La preparación de correo se explica en la [guía de la aplicación de Mail](/es/mail).

El transporte de archivos guarda mensajes `.eml` completos dentro de `storage/mail`; no contacta con SMTP ni entrega al destinatario. El directorio debe poder escribirse y su sistema de archivos debe admitir enlaces duros. Abre el mensaje generado en un cliente de correo y sigue su URL real de recuperación o verificación. No pegues un marcador de ejemplo en el navegador. Consulta [preparar e inspeccionar el primer mensaje](/es/mail#preparar-e-inspeccionar-el-primer-mensaje) para los detalles del transporte y [SMTP](/es/mail/transports-and-extensions) al pasar a entrega real.

Reinicia la aplicación tras modificar `.env`. Mantén la misma clave entre emisión y validación del enlace; no la regeneres para resolver una configuración de correo. Los archivos de `resources/views/auth` y `resources/views/emails` indicados después deben pertenecer a esta aplicación y `bootstrap/app.py` debe cargar `web="routes/web.py"` antes de `app.create()`.

## Activar las páginas predeterminadas

**Alternativa opcional para un flujo aún no implementado.** Conserva tus rutas actuales si ya resuelven login, registro y recuperación. `Route.auth()` registra un conjunto completo y no debe superponerse a ellas; no es un requisito para inyectar `PasswordBroker`.

Conserva una sola llamada a `Route.auth()`. Si utilizaste las rutas manuales `/login` y `/logout` de la guía de sesiones, sustituye esas definiciones duplicadas antes de activar el helper; conserva la ruta `/home` de tu aplicación.

En `routes/web.py`, registra una sola vez:

```python
from orionis.support.facades import Route

Route.auth()
```

El helper debe ejecutarse en el contexto de rutas WEB, que proporciona sesión y protección CSRF. Registra diez rutas:

| Método y URL | Acción | Nombre de ruta | Acceso |
| --- | --- | --- | --- |
| `GET /login` | `LoginController.index` | Sin nombre. | Invitados. |
| `POST /login` | `LoginController.login` | `login` | Invitados. |
| `GET /sign-up` | `RegisterController.index` | Sin nombre. | Invitados. |
| `POST /sign-up` | `RegisterController.register` | `register` | Invitados. |
| `GET /forgot-password` | `ForgotPasswordController.index` | Sin nombre. | Invitados. |
| `POST /forgot-password` | `ForgotPasswordController.sendResetLinkEmail` | `forgot-password` | Invitados. |
| `GET /reset-password` | `ForgotPasswordController.showResetForm` | `password.reset` | Invitados. |
| `POST /reset-password` | `ForgotPasswordController.resetPassword` | `password.update` | Invitados. |
| `GET /verify-email` | `RegisterController.verifyEmail` | `verify-email` | Cualquier visitante. |
| `POST /logout` | `LoginController.logout` | `logout` | Sesión autenticada. |

Las primeras ocho rutas utilizan `GuestMiddleware`; la última, `AuthenticateSessionMiddleware`. La verificación admite visitantes con o sin sesión para que un enlace abierto en un navegador autenticado pueda procesarse. Consulta el comportamiento de acceso en [middleware](/es/authentication/middleware).

La estructura de vistas del proyecto es:

```text
resources/views/
├── layouts/auth.html
├── auth/
│   ├── login.html
│   ├── register.html
│   ├── forgot-password.html
│   ├── reset-password.html
│   └── verify-email.html
└── emails/
    ├── reset-password.html
    └── verify-email.html
```

Conserva o adapta estas plantillas para usar los controladores incluidos. `Route.auth()` registra las rutas; no genera archivos de vistas. Los formularios POST deben incluir `{% csrf %}`.

En `bootstrap/app.py`, conserva los archivos de rutas existentes en el mismo registro. Completa la configuración antes de crear la aplicación.

```python
app.withRouting(web="routes/web.py")
app.create()
```

## Recorrido de recuperación de contraseña

1. El usuario abre `/forgot-password` y envía su dirección. `ForgotPasswordSchema` exige un email válido de hasta 255 caracteres.
2. El controlador devuelve una redirección privada al formulario con un mensaje uniforme: si existe una cuenta coincidente recibirá un enlace. La búsqueda y el envío se ejecutan mediante `BackgroundTask` después de la respuesta.
3. `PasswordBroker.issue()` normaliza la dirección, busca la identidad y comprueba el intervalo entre emisiones. Si puede emitir, persiste el digest y entrega el secreto al código de envío.
4. El correo se renderiza con `emails/reset-password.html` y las variables `user_name`, `reset_url` y `expires_minutes`. El enlace apunta a `/reset-password?email=…&token=…` y se construye a partir de `request.baseUrl`, codificando los parámetros con `urlencode()`.
5. Al abrir el enlace, el controlador comprueba el token sin consumirlo y muestra `auth/reset-password.html`. Un enlace inválido devuelve esa vista con estado `400`, sin conservar el email ni el token en el formulario.
6. El usuario envía email, token, contraseña y confirmación. El controlador vuelve a comprobar el enlace, valida `ResetPasswordSchema` y llama a `broker.reset()`.
7. Si el cambio tiene éxito, redirige a `/login` y envía una notificación de cambio en otra tarea de fondo. El usuario debe iniciar sesión con su nueva contraseña.

```mermaid
flowchart TD
    accTitle: Recuperación de contraseña en Orionis
    accDescr: El servidor entrega un enlace privado, valida su prueba y consume el token al actualizar la contraseña dentro de una transacción.
    A[Formulario de recuperación] --> B[Respuesta uniforme al navegador]
    B --> C[Tarea de fondo: issue y correo]
    C --> D[Usuario abre el enlace]
    D --> E{Token vigente y actual}
    E -->|No| F[Formulario inválido: 400]
    E -->|Sí| G[Formulario de nueva contraseña]
    G --> H[Validar contraseña y confirmación]
    H --> I[reset: consumir y actualizar en transacción]
    I --> J{Cambio confirmado}
    J -->|No| F
    J -->|Sí| K[Redirigir a login y notificar por correo]
```

El flujo aplica `Cache-Control: no-store`, `Referrer-Policy: no-referrer` y `X-Robots-Tag: noindex, nofollow` a las respuestas de recuperación. Los valores de contraseña no se guardan como datos antiguos del formulario. Los errores de contraseña se presentan sin perder un enlace que todavía es válido.

`BackgroundTask` es trabajo de la respuesta en el proceso actual; no es una cola duradera. Configura y comprueba el transporte de correo. Si tu aplicación necesita reintentos persistentes de entrega, debe incorporar esa estrategia de envío.

### Completar un restablecimiento en el navegador

**Comprobación opcional de las páginas integradas.** Usa el servidor y origen actuales, una cuenta de pruebas propia y el transporte de correo ya configurado. Los pasos describen las rutas convencionales de `Route.auth()`; adapta los destinos y la inspección del mensaje a tus páginas y mailer si conservaste otro flujo. No necesitas crear Ada, repetir migraciones, cambiar a correo por archivo ni arrancar otro servidor.

1. Abre `/forgot-password` desde una sesión invitada. Si ya iniciaste sesión, utiliza primero el formulario de logout protegido por CSRF o abre una ventana privada. `GuestMiddleware` redirige a un navegador autenticado fuera de las páginas de recuperación.
2. Envía el correo de tu cuenta de pruebas propia; `ada@example.com` solo corresponde a la matriz opcional del seeder de sesiones. El navegador incluye su campo oculto `_csrf` y la cookie. El controlador integrado responde `302` al formulario con el comprobante uniforme. Un correo desconocido recibe la misma redirección y mensaje, sin generar un mensaje para una cuenta coincidente.
3. Espera la entrega en segundo plano e inspecciona el buzón autorizado de esa cuenta. Solo si el mailer actual es `file`, abre su nuevo `.eml` en la ruta configurada, normalmente `storage/mail`. Sigue el enlace real `/reset-password?email=…&token=…`; el GET responde `200` y conserva el correo y secreto de 43 caracteres en campos ocultos. Abrirlo todavía no cambia la contraseña.
4. Envía `ChangedLocalPassword123!` en ambos campos de contraseña. El formulario incluye correo oculto, token y CSRF actual. Si todo es correcto, el controlador integrado responde `302` a `/login` y prepara el correo de notificación del cambio. Inicia sesión con la contraseña nueva; la anterior ya no funciona.
5. Vuelve a abrir el enlace consumido. El formulario de restablecimiento responde `400`; el secreto no puede reutilizarse. Un enlace expirado o manipulado se rechaza igual. Una solicitud nueva inmediata puede no producir otro mensaje debido al throttle por correo explicado más abajo.

Utiliza el enlace real del mensaje en lugar de elegir un token manualmente. `419` indica que el POST carecía de la prueba de sesión/CSRF correspondiente. Si el navegador muestra errores de validación, corrige los campos mientras el enlace siga vigente; el comprobante `302` no demuestra por sí solo una entrega de correo correcta, por lo que debes inspeccionar la salida del transporte de archivos o los logs de aplicación.

### Configuración de PasswordBroker

| Opción en `auth.passwords` | Variable de entorno | Predeterminado |
| --- | --- | --- |
| `table` | `AUTH_PASSWORD_RESET_TABLE` | `password_reset_tokens` |
| `expiration` | `AUTH_PASSWORD_RESET_EXPIRATION` | `60` minutos. |
| `throttle` | `AUTH_PASSWORD_RESET_THROTTLE` | `60` segundos. |

`throttle` limita la emisión por dirección con un registro persistido; no es un límite general de peticiones HTTP por IP. La sustitución de un token tras ese intervalo invalida el anterior. Consumirlo no elimina el registro ni reinicia el plazo de emisión: se conserva la fecha para respetar ese intervalo. La dirección se normaliza con `strip().lower()`; almacena los correos con una convención compatible.

Si el modelo utiliza una conexión ORM específica, el broker utiliza esa conexión para el registro de recuperación y su transacción. Las tablas de credenciales necesarias para la revocación deben estar disponibles en ella. Consulta todas las opciones en [configuración de guards](/es/authentication/configuration-and-guards).

## Verificación del correo

El modelo `User` predeterminado incluye el marcador `MustVerifyEmail`. La integración de registro lo utiliza para exigir verificación:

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

El marcador no agrega columnas ni métodos al modelo. `users` debe incluir `active` y `email_verified_at`, como en la definición de tabla del proyecto.

### Probar registro y activación localmente

Con el correo de archivos configurado, abre `/sign-up` como invitado. Envía un correo nuevo como `grace@example.com`, el nombre completo `Grace Hopper` y la misma contraseña fuerte en los dos campos. Un correo ya presente en `users.email` no supera la validación de unicidad. El formulario aporta CSRF automáticamente.

Después del comprobante `302`, abre el `.eml` de verificación dentro de `storage/mail` y sigue su URL real `/verify-email?id=…`. La página responde `200` con el estado verificado; ya es posible iniciar sesión porque `active` vale true. El controlador no inicia una sesión de navegador por ti. Abrir de nuevo el enlace informa `already_verified`; modificar el identificador cifrado informa `invalid`, también en la vista de verificación.

El seeder local de la guía de sesiones asigna `active=True` deliberadamente y por eso omite este ejercicio de registro. Para observar el estado inactivo anterior a verificar, registra una cuenta **nueva** en lugar de volver a sembrar Ada. Un usuario con `MustVerifyEmail` sin activar no puede iniciar sesión solo porque el registro haya devuelto una redirección.

### Desde el registro hasta la activación

1. `POST /sign-up` valida los datos y guarda el usuario con la contraseña generada por `Hash.make()`.
2. Si el objeto es `MustVerifyEmail`, lo crea con `active=False` y, después de confirmar la creación, prepara una tarea de fondo para enviar el correo.
3. El mensaje utiliza `emails/verify-email.html`, las variables `user_name` y `verification_url`, y un enlace `/verify-email?id=…`. El valor cifra `str(user.getAuthIdentifier())` con `Crypt` y la clave de la aplicación.
4. `GET /verify-email` descifra el identificador, busca el usuario y muestra `auth/verify-email.html` con uno de estos estados:

| Estado de la vista | Resultado |
| --- | --- |
| `verified` | Se establece `active=True` y `email_verified_at` con el momento actual. |
| `already_verified` | El usuario ya tenía fecha de verificación; se muestra esa información. |
| `invalid` | Falta el valor, no se puede descifrar o la cuenta ya no existe. |

La activación permite el acceso de sesión normal; el controlador no llama a `Auth.login()`. Si el modelo no incorpora `MustVerifyEmail`, el registro predeterminado no envía este correo ni fuerza `active=False` por verificación. La creación se confirma antes de preparar el envío. Un fallo, cancelación o veto del modelo impide confirmar el registro; un fallo posterior de entrega no deshace una cuenta ya confirmada.

El enlace identifica la cuenta mediante un valor cifrado; no usa la tabla de recuperación ni configura un vencimiento específico. Cambiar la clave de la aplicación impide descifrar enlaces anteriores. Si necesitas un plazo de validez, reenvío controlado o vincular la comprobación a un cambio de dirección, incorpora esas reglas en tus propios controladores.

## Adaptar los controladores

`Route.auth()` permite sustituir cada componente de forma independiente mediante `login_controller=`, `register_controller=` y `forgot_password_controller=`. Los componentes que no indiques conservan su implementación predeterminada.

Por ejemplo, un controlador de recuperación puede heredar el flujo y cambiar la plantilla inicial sin volver a registrar todas las rutas. Crea `app/http/controllers/recovery_pages_controller.py`:

```python
from orionis.http import HTMLResponse, response
from orionis.http.default.controllers.forgot_password_controller import (
    ForgotPasswordController,
)


class RecoveryPagesController(ForgotPasswordController):
    """Customize the built-in recovery form."""

    async def index(self) -> HTMLResponse:
        """
        Render the application's customized recovery form.

        Returns
        -------
        HTMLResponse
            Recovery page with private-cache and referrer headers.
        """
        rendered = await response.view("account.recover")
        rendered.setHeader("Cache-Control", "no-store")
        rendered.setHeader("Referrer-Policy", "no-referrer")
        rendered.setHeader("X-Robots-Tag", "noindex, nofollow")
        return rendered
```

En lugar de la llamada anterior a `Route.auth()`, utiliza:

```python
from app.http.controllers.recovery_pages_controller import RecoveryPagesController
from orionis.support.facades import Route

Route.auth(forgot_password_controller=RecoveryPagesController)
```

Crea `resources/views/account/recover.html` con el formulario correspondiente:

```jinja
{% extends "layouts/auth.html" %}
{% block title %}Recover your account{% endblock %}
{% block auth_heading %}Recover your account{% endblock %}
{% block auth_form %}
  <form action="{{ route('forgot-password') }}" method="post">
    {% csrf %}
    <label for="email">Email address</label>
    <input id="email" name="email" type="email" maxlength="255" required>
    <button type="submit">Send reset link</button>
  </form>
{% endblock %}
```

Si sustituyes un controlador completo, conserva las acciones esperadas por las rutas: `index/login/logout`, `index/register/verifyEmail` o `index/sendResetLinkEmail/showResetForm/resetPassword`, según el componente. No registres a la vez `Route.auth()` y una segunda copia de esas mismas rutas.

El controlador predeterminado resuelve el modelo configurado, pero conserva su contrato de datos: utiliza `name`, `email` y `password`, y la verificación utiliza `active` y `email_verified_at`. Además, `RegisterSchema` comprueba la unicidad en `users.email`. Si cambias esa tabla, sus campos o el ciclo de activación, adapta también el schema, los controladores y sus vistas. `MustVerifyEmail` es el marcador de ese flujo, no un middleware general que proteja todas las rutas API. La emisión y revocación de credenciales API se explican en [autenticación con tokens](/es/authentication/personal-access-tokens).
