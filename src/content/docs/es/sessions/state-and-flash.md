---
title: "Estado de usuario y formularios con flash"
description: "Accede a la sesión por inyección o fachada, conserva datos del navegador y recupera formularios, errores y avisos después de una redirección."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Una sesión conserva pequeñas preferencias o estado temporal entre peticiones del mismo navegador. Este tutorial construye un formulario de borrador, avisos y cuatro formas de acceder a su sesión. La cookie contiene un identificador opaco; el borrador lo guarda el driver del servidor, no esa cookie. Utiliza una base de datos u otro almacenamiento de dominio para registros que deban permanecer.

Empieza con [la aplicación local de sesiones](/es/sessions#session-demo). Utiliza sus dependencias, clave, driver de sesiones, política de cookie y registro WEB existentes. Los ejemplos permiten visitantes anónimos: no necesitan modelo `User`, login, `auth:migrate` ni tablas de negocio. Conserva la cookie del navegador durante el ejercicio. El almacenamiento de sesiones en base de datos requiere su propia preparación, explicada en [almacenamiento](/es/sessions/stores-and-concurrency).

Integra los archivos y añade las rutas al archivo WEB ya registrado, conservando sus demás rutas. Las operaciones requieren el perfil automático de sesión y CSRF: no las declares `.public` ni las muevas a API. Usa el servidor, origen y política de cookies actuales; recarga ese proceso por su flujo habitual solo si los cambios lo requieren.

Los formularios y avisos renderizados utilizan `Cache-Control: no-store, private` porque su HTML contiene campos, errores o CSRF de cada navegador. Esa política de caché de respuesta no cifra ni protege por sí sola los payloads guardados por el driver de sesión en el servidor.

## Acceder a la sesión actual

Crea `app/http/controllers/session_access_controller.py`. El controlador compara la misma sesión de petición por constructor, inyección en método, fachada y estado del request:

```python
from orionis.http import JSONResponse, Request, response
from orionis.http.base import BaseController
from orionis.session.contracts import ISession
from orionis.support.facades import Session


class SessionAccessController(BaseController):
    """Compare the public ways to read one request's session."""

    def __init__(self, session: ISession) -> None:
        """
        Retain the session injected for this controller invocation.

        Parameters
        ----------
        session : ISession
            Session bound to the current WEB request.

        Returns
        -------
        None
            Store the request-scoped dependency.
        """
        self._session = session

    async def readConstructor(self) -> JSONResponse:
        """
        Read a preference through the constructor dependency.

        Returns
        -------
        JSONResponse
            Selected locale or the application fallback.
        """
        return response.json({"locale": self._session.get("locale", "en")})

    async def readAction(self, session: ISession) -> JSONResponse:
        """
        Compare method injection with the constructor dependency.

        Parameters
        ----------
        session : ISession
            Session bound to the current WEB request.

        Returns
        -------
        JSONResponse
            Locale and confirmation that both dependencies are the same object.
        """
        return response.json({
            "locale": session.get("locale", "en"),
            "same_session": session is self._session,
        })

    async def readFacade(self) -> JSONResponse:
        """
        Read the request binding through the scoped facade.

        Returns
        -------
        JSONResponse
            Locale and confirmation of the facade binding.
        """
        return response.json({
            "locale": Session.get("locale", "en"),
            "same_session": Session.scopedInstance() is self._session,
        })

    async def readRequest(self, request: Request) -> JSONResponse:
        """
        Read the session attached by WEB middleware.

        Parameters
        ----------
        request : Request
            Current WEB request with session and CSRF state.

        Returns
        -------
        JSONResponse
            Locale and confirmation of the request-state binding.
        """
        current: ISession = request.state.session
        return response.json({
            "locale": current.get("locale", "en"),
            "same_session": current is self._session,
        })
```

### Inyección en el constructor

El contenedor construye el controlador dentro de la petición WEB y entrega `ISession` a `__init__`. `readConstructor()` utiliza esa dependencia. No construyas la sesión manualmente, registres este controlador como singleton ni conserves su dependencia de petición en una tarea en segundo plano.

### Inyección en una acción

La anotación `session: ISession` de `readAction()` solicita inyección en método. Recibe el mismo objeto del constructor y por eso `same_session` vale `true`. La comparación ocurre dentro de una petición; otras peticiones tienen objetos de ejecución independientes aunque restauren los mismos datos guardados.

### Fachada Session

`Session` desde `orionis.support.facades` resuelve la sesión del scope. `get()`, `put()` y las demás operaciones de estado son síncronas; no escribas `await Session.get(...)`. `Session.scopedInstance()` también es síncrono. `await Session.resolve()` es otra forma de obtener ese objeto; importar la fachada o arrancar la aplicación no crea una sesión utilizable fuera del scope de petición.

```python
from orionis.session.contracts import ISession
from orionis.support.facades import Session


async def current_draft(app):
    session = await Session.resolve()
    assert session is await app.make(ISession)
    return session.get("draft")
```

### Desde Request

`StartSessionMiddleware` adjunta la sesión a `request.state.session` antes del controlador. En estas rutas WEB es el mismo `ISession`; esa propiedad no activa sesiones en una ruta API ordinaria.

Añade a `routes/web.py`:

```python
from app.http.controllers.session_access_controller import SessionAccessController
from orionis.support.facades import Route


Route.group(prefix="/sessions/access", routes=[
    Route.get("/constructor", [SessionAccessController, "readConstructor"]),
    Route.get("/action", [SessionAccessController, "readAction"]),
    Route.get("/facade", [SessionAccessController, "readFacade"]),
    Route.get("/request", [SessionAccessController, "readRequest"]),
])
```

Abre `/sessions/access/constructor`: responde `200` y `{"locale":"en"}` si esa preferencia no existe. `/sessions/access/action`, `/facade` y `/request` devuelven `200`, el mismo valor predeterminado y `"same_session":true`. Solo se devuelven valores públicos seleccionados, nunca la sesión completa ni su identificador.

## Leer, escribir y eliminar datos

Todas estas operaciones son síncronas. Los métodos que modifican estado devuelven `None`; no los encadenes como constructores de respuestas.

| Método | Significado |
| --- | --- |
| `get(key, default=None)` | Leer la clave exacta o el valor predeterminado. |
| `put(key, value)` | Guardar un valor cambiado y activar el estado perezoso cuando corresponda. |
| `has(key)` | Comprobar presencia, incluso con un valor `None`. |
| `forget(key)` | Eliminar esa clave si existe. |
| `all()` | Copiar el mapping exterior, incluidos valores del framework. |
| `clear()` | Eliminar todos los valores sin solicitar revocar el identificador. |

Para comprobar solo el estado, ejecuta este fragmento dentro del `handle()` de un comando existente. Este objeto propio no sustituye la sesión de una petición ni usa cookies o persiste en un backend:

```python
from orionis.session.session import Session as SessionState

state = SessionState()
assert state.id is None
assert not state.started
assert state.get("locale", "en") == "en"
state.put("selection", None)
assert state.has("selection")
state.put("draft", {"subject": "Start"})
assert state.get("draft.subject") is None
snapshot = state.all()
assert snapshot["draft"] is state.get("draft")
selected = state.get("selection")
state.forget("selection")
assert selected is None
assert not state.has("selection")
state.setPreviousUrl("/sessions/draft")
assert state.getPreviousUrl() == "/sessions/draft"
state.clear()
assert state.all() == {}
assert state.id is not None
assert not state.invalidated
```

Las claves son literales: `get("draft.subject")` no recorre el diccionario guardado bajo `draft`. `all()` es superficial y su diccionario anidado sigue compartido. Para actualizar una colección, cópiala, cambia sus valores y entrega el reemplazo a `put()`. Escribir un valor igual no marca un cambio nuevo; los valores mutables pueden requerir persistencia conservadora. No devuelvas `all()` desde un endpoint: puede contener CSRF, autenticación, navegación y bolsas flash.

Orionis **no tiene `pull` nativo**. Para una clave de aplicación, `get()` seguido de `forget()` expresa leer y eliminar dentro de la petición, como arriba. No es una operación atómica entre peticiones concurrentes ni sirve como prueba de seguridad de un solo uso. `clear()` elimina también datos CSRF y de autenticación, pero no expira la cookie. Utiliza `Auth.logout()` para un logout autenticado y consulta [rotación e invalidación](/es/sessions/configuration-and-security) antes de manipular el ciclo de sesión.

Llama a esta función desde una acción web autenticada.

```python
from orionis.session.contracts import ISession
from orionis.support.facades import Auth


async def sign_out(session: ISession):
    session.forget("draft")
    await Auth.logout()
```

## Datos flash: esta petición y la siguiente

`flash(key, value)` deja leer un valor durante la petición actual y **la siguiente petición que inicie esa sesión**. Otra posterior lo elimina. Leer con `getFlash()` no lo consume y `get()` no busca en flash. Una llamada AJAX a una ruta WEB u otra página WEB puede ser esa siguiente petición; flash no pertenece a una URL de destino concreta.

Crea `app/http/controllers/session_notice_controller.py`:

```python
from orionis.http import HTMLResponse, RedirectResponse, response
from orionis.http.base import BaseController
from orionis.session.contracts import ISession


class SessionNoticeController(BaseController):
    """Demonstrate one-request notices and an explicit extra redirect."""

    async def show(self) -> HTMLResponse:
        """
        Render the notice page and its CSRF-protected forms.

        Returns
        -------
        HTMLResponse
            HTML showing the current flash value when present.
        """
        return await response.view(
            "sessions.notice", current_notice=None,
            headers={"Cache-Control": "no-store, private"},
        )

    async def publish(self, session: ISession) -> RedirectResponse:
        """
        Flash a notice and redirect to its next-request display.

        Parameters
        ----------
        session : ISession
            Session bound to the current WEB request.

        Returns
        -------
        RedirectResponse
            Redirect to the notice page.
        """
        session.flash("notice", "Changes saved.")
        return response.redirect("/sessions/notices", 303)

    async def viaReview(self, session: ISession) -> RedirectResponse:
        """
        Prepare a notice for a two-redirect workflow.

        Parameters
        ----------
        session : ISession
            Session bound to the current WEB request.

        Returns
        -------
        RedirectResponse
            Redirect to the intermediate review action.
        """
        session.flash("notice", "Changes saved through review.")
        return response.redirect("/sessions/notices/continue", 303)

    async def continueNotice(self, session: ISession) -> RedirectResponse:
        """
        Carry one known notice across an additional redirect.

        Parameters
        ----------
        session : ISession
            Session bound to the current WEB request.

        Returns
        -------
        RedirectResponse
            Redirect after flashing the selected notice again.
        """
        notice = session.getFlash("notice")
        if notice is not None:
            session.flash("notice", notice)
        return response.redirect("/sessions/notices", 303)

    async def current(self) -> HTMLResponse:
        """
        Render a message without storing it in the session.

        Returns
        -------
        HTMLResponse
            HTML containing a message scoped to this rendering only.
        """
        return await response.view(
            "sessions.notice", current_notice="Preview only.",
            headers={"Cache-Control": "no-store, private"},
        )
```

Añade sus rutas:

```python
from app.http.controllers.session_notice_controller import SessionNoticeController
from orionis.support.facades import Route


Route.group(prefix="/sessions/notices", routes=[
    Route.get("", [SessionNoticeController, "show"]),
    Route.post("", [SessionNoticeController, "publish"]),
    Route.post("/via-review", [SessionNoticeController, "viaReview"]),
    Route.get("/continue", [SessionNoticeController, "continueNotice"]),
    Route.get("/current", [SessionNoticeController, "current"]),
])
```

Crea `resources/views/sessions/notice.html`:

```jinja
<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Session notices</title></head>
<body>
  <h1>Session notices</h1>
  {% if flash("notice") %}
    <p role="status">{{ flash("notice") }}</p>
  {% endif %}
  {% if current_notice %}<p>{{ current_notice }}</p>{% endif %}
  <form method="post" action="/sessions/notices">
    {% csrf %}
    <button type="submit">Publish notice</button>
  </form>
  <form method="post" action="/sessions/notices/via-review">
    {% csrf %}
    <button type="submit">Publish through review</button>
  </form>
</body>
</html>
```

Abre primero `/sessions/notices` para obtener la cookie y el CSRF del formulario. Al pulsar **Publish notice**, el POST recibe `303` y la página `200` de destino muestra `Changes saved.`. Actualiza ese GET: el aviso desaparece. La plantilla consulta flash dos veces, en la condición y en la salida; leer no consume el valor.

**Publish through review** añade un `303` intermedio mediante `/sessions/notices/continue`. Esa acción lee un aviso conocido y vuelve a llamar a `flash()` antes de redirigir. Sin esa escritura explícita, la página final llegaría demasiado tarde para mostrar el flash original. Actualizar la página final sigue eliminándolo.

| Operación conocida | Comportamiento nativo de Orionis |
| --- | --- |
| `flash()` | Disponible ahora y en la siguiente petición de sesión. Un valor nuevo de la misma clave tiene prioridad sobre el heredado. |
| `now` | No está implementado. Pasa `current_notice` como contexto de vista para un mensaje de esa renderización, como hace `/sessions/notices/current`. |
| `keep` / `reflash` | No están implementados. Vuelve a flashear valores conocidos seleccionados en la petición intermedia; no leas ni alteres bolsas flash privadas. |

`withFlash("notice", message)` en una redirección es la comodidad equivalente de respuesta: el middleware lo escribe antes de persistir. No llames además a `session.flash()` para la misma respuesta. Flash es estado temporal de presentación, no una cola duradera ni almacenamiento permanente de dominio.

## Formulario completo: borrador, errores y redirección

Este flujo guarda deliberadamente dos campos de texto sin secretos. Admite **validación explícita** e **inyección automática del schema** con las mismas reglas y la misma lista acotada de campos permitidos para old input. No guarda un modelo en base de datos.

### Declarar el formulario y su política de datos anteriores

Crea `app/http/schemas/session_draft.py`:

```python
from orionis.schemas import Schema
from orionis.schemas.constraints import MaxLength, MinLength, Pattern
from orionis.schemas.fields import Field

_SUBJECT_LIMIT = 120
_BODY_LIMIT = 2000


class SessionDraftInput(Schema):
    """Validate the two text fields accepted by the session draft form."""

    subject: Field[
        str,
        MinLength(1, message="Enter a subject."),
        MaxLength(_SUBJECT_LIMIT),
        Pattern(r"\S", message="Enter a nonblank subject."),
    ]
    body: Field[str, MaxLength(_BODY_LIMIT)] = ""


def old_draft_input(values: dict[str, object]) -> dict[str, str]:
    """
    Select bounded text fields safe to repopulate in this form.

    Parameters
    ----------
    values : dict[str, object]
        Submitted fields considered for safe form repopulation.

    Returns
    -------
    dict[str, str]
        Allowlisted subject and body values without unrelated submitted fields.
    """
    limits = {"subject": _SUBJECT_LIMIT, "body": _BODY_LIMIT}
    return {
        field: value[:limit]
        for field, limit in limits.items()
        if isinstance(value := values.get(field), str)
    }
```

El asunto necesita 1–120 caracteres y al menos uno que no sea espacio; el cuerpo es texto opcional de hasta 2000 caracteres. El comportamiento habitual del schema ignora campos adicionales, incluido `_csrf` del formulario; el controlador guarda solo valores declarados. `old_draft_input()` selecciona por separado `subject` y `body` de tipo texto y limita sus longitudes. Los nombres repetidos llegan como listas y no superan el requisito de cadena del schema; tampoco se copian a old input.

Crea `app/http/controllers/session_draft_controller.py`:

```python
from app.http.schemas.session_draft import SessionDraftInput, old_draft_input
from orionis.http import HTMLResponse, RedirectResponse, Request, response
from orionis.http.base import BaseController
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.validator import Schema as Validator
from orionis.session.contracts import ISession


class SessionDraftController(BaseController):
    """Store a small draft and choose an explicit form error policy."""

    def __init__(self, session: ISession) -> None:
        """
        Retain the current request session for draft actions.

        Parameters
        ----------
        session : ISession
            Session bound to the current WEB request.

        Returns
        -------
        None
            Store the injected session dependency.
        """
        self._session = session

    async def edit(self) -> HTMLResponse:
        """
        Render the saved draft and any flashed form feedback.

        Returns
        -------
        HTMLResponse
            HTML form populated from stored state and old input.
        """
        draft = self._session.get("draft", {"subject": "", "body": ""})
        return await response.view(
            "sessions.draft", draft=draft,
            headers={"Cache-Control": "no-store, private"},
        )

    async def save(self, request: Request) -> RedirectResponse:
        """
        Validate selected fields explicitly and redirect with safe feedback.

        Parameters
        ----------
        request : Request
            Current WEB request with session and CSRF state.

        Returns
        -------
        RedirectResponse
            Redirect with field errors or a successful save notice.
        """
        submitted = await request.data()
        selected = {
            field: submitted[field]
            for field in ("subject", "body")
            if field in submitted
        }
        try:
            payload = await Validator.validate(selected, SessionDraftInput)
        except ValidationException as error:
            return (
                response.redirect("/sessions/draft", 303)
                .withInput(old_draft_input(submitted))
                .withErrors(error)
            )
        return self._store(payload)

    async def saveValidated(self, payload: SessionDraftInput) -> RedirectResponse:
        """
        Store the schema validated automatically before this action.

        Parameters
        ----------
        payload : SessionDraftInput
            Validated draft fields supplied by the validator.

        Returns
        -------
        RedirectResponse
            Redirect after saving the validated draft.
        """
        return self._store(payload)

    def _store(self, payload: SessionDraftInput) -> RedirectResponse:
        """
        Persist only the draft fields accepted by the schema.

        Parameters
        ----------
        payload : SessionDraftInput
            Validated draft fields supplied by the validator.

        Returns
        -------
        RedirectResponse
            Redirect carrying a one-request success notice.
        """
        self._session.put("draft", {
            "subject": payload.subject,
            "body": payload.body,
        })
        return response.redirect("/sessions/draft", 303).withFlash(
            "notice", "Draft saved.",
        )

    async def discard(self) -> RedirectResponse:
        """
        Remove this draft without clearing unrelated session values.

        Returns
        -------
        RedirectResponse
            Redirect carrying a one-request discard notice.
        """
        self._session.forget("draft")
        return response.redirect("/sessions/draft", 303).withFlash(
            "notice", "Draft discarded.",
        )
```

`save()` selecciona los dos campos e invoca explícitamente `await Validator.validate(...)`, capturando únicamente un rechazo de validación. `saveValidated()` recibe un `SessionDraftInput` validado previamente por el contenedor; una entrada inválida no llega a esa acción. Ambos caminos correctos utilizan `_store()`, que guarda el borrador persistente y encola un aviso. El middleware de sesión lo persiste; no necesitas guardar la sesión explícitamente.

### Mantener la lista permitida en la validación automática

La validación WEB nativa normalmente redirige con errores y datos anteriores enviados tras filtrar seis nombres sensibles habituales. Ese filtrado **no es una lista general de campos permitidos ni una redacción recursiva**. Este formulario utiliza un pequeño middleware de ruta para conservar únicamente sus campos seguros incluso cuando la validación automática falla antes del controlador. Crea `app/http/middleware/session_draft_errors.py`:

```python
from app.http.schemas.session_draft import old_draft_input
from orionis.http import Request, Response, response
from orionis.http.middleware import BaseMiddleware, NextCallable
from orionis.schemas.exceptions import ValidationException


class SessionDraftErrors(BaseMiddleware):
    """Apply the draft allowlist when automatic validation rejects input."""

    async def handle(self, request: Request, call_next: NextCallable) -> Response:
        """
        Return structured errors or safely repopulate the draft form.

        Parameters
        ----------
        request : Request
            Current WEB request with session and CSRF state.
        call_next : NextCallable
            Remaining route middleware and controller invocation.

        Returns
        -------
        Response
            Controller response, JSON validation errors, or an allowlisted redirect.
        """
        try:
            return await call_next()
        except ValidationException as error:
            if request.wantsJson() or request.isAjax():
                return response.json(error.error(), status_code=422)
            return (
                response.redirect("/sessions/draft", 303)
                .withInput(old_draft_input(await request.data()))
                .withErrors(error)
            )
```

Captura solamente `ValidationException`. Los errores del navegador reciben el mismo `303` al formulario que la validación explícita; los errores JSON/AJAX reciben `422` sin flashear la entrada completa. Los fallos de lectura del body, rechazo CSRF, cancelación y almacenamiento mantienen su manejo propio. Es una política de aplicación para este formulario, no un cambio global de validación.

Añade a `routes/web.py`:

```python
from app.http.controllers.session_draft_controller import SessionDraftController
from app.http.middleware.session_draft_errors import SessionDraftErrors
from orionis.support.facades import Route


Route.get("/sessions/draft", [SessionDraftController, "edit"])
Route.post("/sessions/draft", [SessionDraftController, "save"])
Route.post(
    "/sessions/draft/validated", [SessionDraftController, "saveValidated"],
).middleware(SessionDraftErrors)
Route.post("/sessions/draft/discard", [SessionDraftController, "discard"])
```

Crea `resources/views/sessions/draft.html`. El endpoint del botón de previsualización se añade en la sección siguiente; incorpora ese archivo y ruta antes de usarlo.

```jinja
<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Session draft</title></head>
<body>
  <h1>Session draft</h1>
  {% if flash("notice") %}<p role="status">{{ flash("notice") }}</p>{% endif %}
  {% if errors.any() %}
    <p role="alert">{{ errors.first() }}</p>
    <ul>
      {% for field, messages in errors.all().items() %}
        {% for message in messages %}<li>{{ field }}: {{ message }}</li>{% endfor %}
      {% endfor %}
    </ul>
  {% endif %}
  <form method="post" action="/sessions/draft">
    {% csrf %}
    <label for="subject">Subject</label>
    <input id="subject" name="subject" maxlength="120"
           value="{{ old('subject', draft.subject) }}">
    {% if errors.has("subject") %}<p>{{ errors.first("subject") }}</p>{% endif %}
    <label for="body">Body</label>
    <textarea id="body" name="body" maxlength="2000">{{ old("body", draft.body) }}</textarea>
    {% for message in errors.get("body") %}<p>{{ message }}</p>{% endfor %}
    <button type="submit">Save explicitly</button>
    <button type="submit" formaction="/sessions/draft/validated">Save by injection</button>
    <button type="submit" formaction="/sessions/draft/preview">Preview an error</button>
  </form>
  <form method="post" action="/sessions/draft/discard">
    {% csrf %}
    <button type="submit">Discard draft</button>
  </form>
  {% set current_session = session() %}
  {% if current_session %}<p>Saved draft: {{ current_session.has("draft") }}</p>{% endif %}
</body>
</html>
```

### Ejecutar el formulario de principio a fin

1. Abre `/sessions/draft`: responde `200`, inicialmente sin valores y con campos ocultos `_csrf`. El navegador conserva la cookie de sesión automáticamente.
2. Escribe texto en el cuerpo y deja vacío el asunto. **Save explicitly** envía a `/sessions/draft`, recibe `303` y el siguiente GET muestra los errores y el cuerpo enviado. Actualiza otra vez: errores y valores anteriores desaparecen porque eran flash; el borrador guardado no cambió.
3. Envía `Release notes` y un cuerpo corto. La página `200` de destino muestra `Draft saved.` y el texto guardado. Actualiza: desaparece el aviso, pero el borrador continúa.
4. Prueba campos vacíos o repetidos con **Save by injection**. El schema los rechaza antes de ejecutar `saveValidated()`; el middleware de ruta repuebla el formulario de forma segura. Una entrada válida se guarda mediante el mismo `_store()`.
5. Pulsa **Discard draft**. Su POST elimina solamente `draft`, recibe `303` y la página siguiente queda vacía con `Draft discarded.`. Las otras preferencias de sesión permanecen.

Para validar como JSON/AJAX, envía POST a `/sessions/draft/validated` con `Accept: application/json`, la misma cookie y el `X-CSRF-Token` actual y un asunto inválido. Recibirás `422` con `message` y `errors` agrupados. Un CSRF ausente o de otra sesión recibe `419` antes de validar; corregir los campos no repara una cookie ausente. Estos POST siguen siendo peticiones WEB aunque su respuesta sea JSON.

### Qué conserva cada método

| Escritura | Lectura en Python | Lectura en plantilla |
| --- | --- | --- |
| `put("draft", values)` | `get("draft")` | `session().get("draft")` |
| `flash("notice", message)` o `withFlash(...)` | `getFlash("notice")` | `flash("notice")` |
| `flashInput(values)` o `withInput(values)` | `getOldInput("subject", "")` | `old("subject", "")` |
| `flashErrors(errors)` o `withErrors(errors)` | `getErrors()` | `errors.first("subject")` |

También puedes comprobar estos métodos directos con estado aislado; cada campo flasheado se selecciona explícitamente:

```python
from orionis.session.session import Session as SessionState

state = SessionState()
state.flashInput({"subject": "Release notes"})
state.flashInput({"body": "Short public draft"})
state.flashErrors({"subject": "Review this subject."})
assert state.getOldInput("subject") == "Release notes"
assert state.getOldInput("body") == "Short public draft"
assert state.getOldInput("password") is None
assert state.getErrors() == {"subject": ["Review this subject."]}
state.flash("notice", "Ready for review.")
assert state.getFlash("notice") == "Ready for review."
assert state.get("notice") is None
```

`withInput()` utiliza el mapping que entregas; no recopila el request por sí solo. Su filtro integrado elimina exactamente estos nombres de primer nivel y distingue mayúsculas: `_csrf`, `csrf_token`, `current_password`, `new_password`, `password` y `password_confirmation`. No cubre un secreto llamado `api_key`, `Password` o anidado en otro objeto. La lista permitida del ejemplo excluye campos ajenos en lugar de confiar en ese filtro. Tampoco pongas secretos dentro del texto de borrador permitido.

`flashErrors()` acepta un mapping o una excepción de validación compatible y normaliza mensajes a `dict[str, list[str]]`. Las escrituras repetidas de errores/input combinan campos de la petición actual y reemplazan el valor de una clave repetida. No los combinan con la bolsa de la petición anterior. Jinja espera automáticamente `errors.all()`, `any()`, `has()`, `get()` y `first()`; no escribas `await` de Python en expresiones de plantilla.

`old()` devuelve `""` cuando el valor y su predeterminado son `None`. Sin sesión, el helper `session()` devuelve `None`, `old` y `flash` utilizan sus predeterminados y `errors` queda vacío; esas respuestas alternativas no activan persistencia en API. Consulta [validación](/es/validation/controllers-and-http) para las reglas y [globales de vistas](/es/views/globals) para los contratos de helpers.

## Volver a renderizar sin redirección

A veces un formulario rechazado debe devolverse inmediatamente con HTTP `422`. Crea `app/http/controllers/session_draft_preview_controller.py`:

```python
from app.http.schemas.session_draft import old_draft_input
from orionis.http import HTMLResponse, Request, response
from orionis.http.base import BaseController


class SessionDraftPreviewController(BaseController):
    """Demonstrate feedback visible before a view has finished rendering."""

    async def show(self, request: Request) -> HTMLResponse:
        """
        Render current-request feedback without persisting the draft.

        Parameters
        ----------
        request : Request
            Current WEB request with session and CSRF state.

        Returns
        -------
        HTMLResponse
            HTML validation preview with status 422 and immediately visible feedback.
        """
        values = old_draft_input(await request.data())
        return await (
            response.view(
                "sessions.draft", draft={"subject": "", "body": ""},
                headers={"Cache-Control": "no-store, private"},
            )
            .withInput(values)
            .withErrors({"subject": "Review the subject before saving."})
            .withFlash("notice", "The draft has not been saved.")
            .withStatusCode(422)
        )
```

Añade el endpoint a `routes/web.py`:

```python
from app.http.controllers.session_draft_preview_controller import (
    SessionDraftPreviewController,
)
from orionis.support.facades import Route


Route.post("/sessions/draft/preview", [SessionDraftPreviewController, "show"])
```

Pulsa **Preview an error** en el formulario. Recibirás `422` con los valores seguros enviados, el error de revisión y `The draft has not been saved.` en **esa misma respuesta**. El borrador persistente no cambia.

`response.view(...)` y `View.make(...)` devuelven un `PendingView`. Adjunta los datos **antes de esperarlo**: estos métodos escriben flash antes de renderizar y `old`, `errors` y `flash` pueden leerlo ya. Esos valores también permanecen durante la siguiente petición de sesión; no equivale a `now`. Para un mensaje exclusivo de esa renderización, pasa contexto normal de vista como `current_notice` del ejemplo anterior.

En cambio, los datos adjuntos a una redirección/respuesta ya construida quedan encolados para el middleware después de la acción. Añadir `withErrors()` a HTML ya renderizado no regenera ese HTML. Consulta [vistas y respuestas HTML](/es/views/rendering-templates).

Pasa el nombre público validado a una vista existente antes de esperarla.

```python
from orionis.support.facades import View

async def preview(display_name):
    pending = View.make("profile.edit", name=display_name)
    return await pending.withInput({"name": display_name})
```

## Página anterior

Con `track_previous_url=True`, el middleware recuerda navegaciones GET/HEAD 2xx, excluyendo AJAX y peticiones que soliciten JSON. Guarda `request.url`. POST, redirecciones y errores no la reemplazan; navegar a otra página WEB sí lo hace. Ese seguimiento escribe estado aunque el controlador únicamente lea datos.

`getPreviousUrl(default)` consulta ese valor y `setPreviousUrl(url)` lo escribe; el setter no valida el destino. La validación automática de navegador nativa utiliza el historial registrado, un referrer local/del mismo origen y después la URL actual. Este tutorial redirige deliberadamente a la ruta conocida `/sessions/draft`, de modo que otra página no cambie dónde aparecen sus errores. No confíes en URLs arbitrarias proporcionadas por el cliente como destino.

Continúa con [configuración y ciclo de vida](/es/sessions/configuration-and-security) y [almacenamiento y concurrencia](/es/sessions/stores-and-concurrency). Otro navegador o conjunto de cookies tiene estado independiente. Ni flash ni una secuencia de `get`/`put` combina escrituras concurrentes o proporciona una transacción de aplicación.
