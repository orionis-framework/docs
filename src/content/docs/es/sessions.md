---
title: "Sesiones HTTP"
description: "Conserva estado entre peticiones web mediante sesiones del servidor, inyección de dependencias, cookies y datos flash."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Una sesión permite recordar pequeños datos entre las peticiones del mismo navegador. Por ejemplo, una página guarda el tema elegido y otra lo recupera. Los datos se guardan en el servidor; el navegador conserva una cookie con un identificador aleatorio para localizar ese registro.

Guardar `theme="dark"` en sesión no autentica a nadie ni concede permisos. Las sesiones también colaboran con login y protección CSRF, pero esas tareas tienen sus propios controles. Para identidades, contraseñas y logout utiliza [autenticación con sesiones](/es/authentication/session-authentication).

## Vocabulario para seguir el recorrido

| Concepto | Qué significa aquí |
| --- | --- |
| Petición | Una llamada HTTP, como el GET que abre el formulario o el POST que lo envía. |
| Cookie de sesión | El identificador que el navegador devuelve al servidor. No contiene `theme`, la cuenta completa ni la contraseña. |
| Almacén o driver | El lugar donde el servidor guarda el registro: memoria, archivos, caché o base de datos. |
| Sesión de la petición | El objeto `ISession` que el controlador recibe para leer y cambiar ese estado. |
| Dato persistente de sesión | Un valor leído con `get()` y escrito con `put()`; permanece mientras la sesión y su almacén lo conserven. |
| Dato flash | Un aviso o datos de formulario disponibles durante la petición actual y la siguiente que cargue esa sesión. |

No necesitas una cuenta de usuario para el ejemplo de esta página. Construirás un formulario de preferencias anónimo, lo enviarás con CSRF y comprobarás qué se conserva y qué desaparece.

<a id="session-demo"></a>

<a id="preparar-el-proyecto-del-ejemplo"></a>

## Usar el proyecto actual

Usa el runtime WEB de la aplicación actual y su configuración de sesiones existente. Conserva el driver, almacén, nombre de cookie, duración, renovación y opciones HTTPS. No cambies la cookie de una aplicación activa ni su almacenamiento para seguir este ejemplo de formulario. Memory conserva estado en su propio proceso; file/cache/database tienen el alcance descrito en la guía de drivers.

Añade el controlador, la plantilla y las rutas siguientes solo donde falten. Conserva el registro `web` existente en `app.withRouting(...)` y utiliza las rutas de vistas configuradas. El ejemplo no necesita cuentas ni nuevas tablas si el almacén actual ya funciona. Usa el origen del servidor en ejecución en las peticiones; no arranques otro servidor sobre un puerto ocupado.

Integra estas opciones en el arranque existente. Conserva los demás registros y la única llamada final que crea la aplicación.

```python
from orionis.foundation.contracts.application import IApplication



def configure(app: IApplication):
    return app.withRouting(web="routes/web.py")
```

## Cómo se integra con HTTP

Define los endpoints con estado en `routes/web.py`. El pipeline WEB restaura la sesión antes de los middleware de ruta y el controlador, y la guarda al preparar la respuesta. El navegador devuelve su cookie en las siguientes llamadas al mismo host y dentro del ámbito configurado.

```mermaid
flowchart TD
    accTitle: Sesión durante una petición web
    accDescr: La cookie permite restaurar datos en el servidor; el controlador trabaja con la sesión y el middleware persiste los cambios antes de enviar la respuesta.
    A["Petición y cookie de sesión"] --> B["Restaurar registro vigente o crear sesión vacía"]
    B --> C["Avanzar flash y vincular ISession a la petición"]
    C --> D["CSRF, identidad WEB y controlador"]
    D --> E["Aplicar flash de la respuesta y navegación elegible"]
    E --> F["Guardar o invalidar registro y actualizar cookie"]
    F --> G["Enviar la respuesta al navegador"]
```

`StartSessionMiddleware` y `SessionManager` coordinan ese trabajo. No construyas otro `Session()`, llames a `save()` ni registres el middleware de nuevo para una ruta WEB normal. El objeto de estado es de esta petición; el almacén permite reconstruirlo en la siguiente.

Una lectura aislada de una sesión nueva no genera un identificador. Sin embargo, CSRF y el seguimiento de navegación pueden escribir datos aunque tu controlador solo lea. Es normal que el primer GET del formulario ya cree una sesión y envíe una cookie.

Las rutas API no restauran ni guardan una sesión automáticamente. Además, `.public` omite el perfil automático de sesión, CSRF e identidad; una ruta que permite invitados puede conservar el perfil WEB, como este formulario. No marques estas rutas `.public` ni las muevas a API para quitar un error CSRF. Consulta [rutas y perfiles HTTP](/es/http/routing).

Este ejemplo corresponde al adaptador. El middleware web ya guarda la sesión de los controladores.

```python
from orionis.session.manager import SessionManager


async def finish_request(manager: SessionManager, response, session):
    await manager.save(response, session)
    return response
```

## Primer ejemplo: recordar una preferencia

### 1. Crear el controlador

Crea `app/http/controllers/theme_controller.py`:

```python
from orionis.http import HTMLResponse, RedirectResponse, Request, response
from orionis.http.base import BaseController
from orionis.session.contracts import ISession
from orionis.support.facades import View


class ThemeController(BaseController):
    """Remember a browser's theme and report the result of form submissions."""

    async def show(self, session: ISession) -> HTMLResponse:
        """Render the saved theme and the current flash notice.

        Parameters
        ----------
        session : ISession
            Current WEB session supplied by the container.

        Returns
        -------
        HTMLResponse
            Theme form with a CSRF field and private response headers.
        """
        return await View.make(
            "preferences.theme",
            headers={"Cache-Control": "no-store, private"},
            theme=session.get("theme", "system"),
            notice=session.getFlash("notice"),
        )

    async def store(self, request: Request, session: ISession) -> RedirectResponse:
        """Validate the submitted theme and queue one flash notice.

        Parameters
        ----------
        request : Request
            Current WEB request containing the URL-encoded HTML form.
        session : ISession
            Current WEB session receiving the submitted preference.

        Returns
        -------
        RedirectResponse
            A 303 response whose notice is shown on the next session request.
        """
        values = await request.formUrlEncoded()
        theme = values.get("theme")
        if theme not in ("system", "light", "dark"):
            notice = "Choose a supported theme."
        else:
            session.put("theme", theme)
            notice = "Theme saved."
        result = response.redirect("/preferences/theme", 303).withFlash(
            "notice", notice,
        )
        result.setHeader("Cache-Control", "no-store, private")
        return result
```

`ISession` se recibe por inyección de dependencias: Orionis entrega la sesión de la petición al parámetro anotado. Sus métodos de datos son **síncronos**: `session.put()` y `get()` no llevan `await`, aunque la acción sea `async`. Las llamadas que leen el cuerpo o renderizan la vista sí se esperan.

`show` recupera el tema o usa `system` si todavía no hay valor. `store` solo acepta `system`, `light` o `dark`; un valor no permitido conserva el tema anterior y prepara otro aviso. `withFlash()` adjunta el aviso a la respuesta para que el middleware lo escriba una sola vez. No es necesario repetir `session.flash()` para el mismo aviso.

### 2. Registrar las rutas WEB

Añade a `routes/web.py`, sin repetir declaraciones existentes:

```python
from app.http.controllers.theme_controller import ThemeController
from orionis.support.facades import Route


Route.get("/preferences/theme", [ThemeController, "show"])
Route.post("/preferences/theme", [ThemeController, "store"])
```

La ruta GET muestra el formulario. La ruta POST modifica el estado y responde con 303 para que el navegador haga después un GET. Ninguna exige autenticación: todas las personas con su propia sesión pueden elegir el tema.

### 3. Crear la vista y su formulario

Crea `resources/views/preferences/theme.html`:

```jinja
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Theme preference</title>
</head>
<body>
    <h1>Theme preference</h1>
    {% if notice %}
        <p role="status">{{ notice }}</p>
    {% endif %}
    <form method="post" action="/preferences/theme">
        {% csrf %}
        <label for="theme">Theme</label>
        <select id="theme" name="theme">
            {% for value in ["system", "light", "dark"] %}
                <option value="{{ value }}"
                        {% if theme == value %}selected{% endif %}>{{ value }}</option>
            {% endfor %}
        </select>
        <button type="submit">Save</button>
    </form>
</body>
</html>
```

`View.make("preferences.theme", ...)` busca `preferences/theme.html` bajo el directorio de vistas. Las variables `theme` y `notice` provienen de `show`. `{% csrf %}` añade el campo que el pipeline WEB valida al recibir el POST; no es una cookie de autenticación. El formulario HTML envía `application/x-www-form-urlencoded`, que lee `request.formUrlEncoded()`.

### 4. Ejecutar y comprobar cada paso

**Comprobación opcional.** Usa el servidor y origen ya existentes. No es necesario reiniciar, cambiar de store o abrir otro puerto para probar el formulario. Solo si el servidor está detenido, la invocación siguiente ilustra su arranque habitual; conserva el comando y TLS de tu proyecto.

```bash
uv run orionis serve
```

Visita `/preferences/theme` en el origen de tu aplicación actual. `http://127.0.0.1:8000` es únicamente un origen de muestra, no un listener o puerto obligatorio.

| Paso | Resultado esperado |
| --- | --- |
| Abrir la página con un navegador nuevo | HTTP 200, selección `system` y sin aviso. El navegador puede recibir su cookie de sesión configurada. |
| Elegir `dark` y pulsar **Save** | POST 303 y GET 200; queda seleccionado `dark` y aparece `Theme saved.`. |
| Recargar la página | Sigue seleccionado `dark`; el aviso ya no aparece. |
| Abrir otra pestaña del mismo navegador | Comparte la selección, porque comparte la cookie. No es una sesión independiente por pestaña. |
| Abrir una ventana privada sin esa cookie | Empieza con `system`; los dos navegadores no comparten preferencias. |
| Reinicio controlado opcional, solo si es apropiado en tu entorno | Con `file`, la misma cookie y el registro aún vigente, se recupera `dark`. Con `memory`, un proceso nuevo no conserva el registro. |

Usa el mismo host durante la prueba: `localhost` y `127.0.0.1` tienen cookies distintas. Puedes inspeccionar los estados 303/200 y `Set-Cookie` en la pestaña Red de las herramientas del navegador, sin publicar ni copiar el valor de la cookie. Que la cookie no sea legible desde `document.cookie` es normal con HttpOnly.

El aviso flash no se consume al leer `getFlash()`: expira al avanzar las peticiones. Una llamada adicional a otra ruta WEB que cargue esa sesión también puede avanzar ese ciclo. La sesión no es una cola de notificaciones ni almacenamiento permanente de negocio.

## Acceder a la sesión actual

La anotación `ISession`, la fachada `Session` de `orionis.support.facades` y `request.state.session` acceden a la misma sesión de la petición. La [guía de estado y flash](/es/sessions/state-and-flash) muestra archivos y rutas completos para cada alternativa, además de formularios con datos anteriores y errores.

No resuelvas `ISession` al arrancar un provider ni lo conserves en un singleton. Un comando, un job, un servidor MCP o una conexión WebSocket no reciben automáticamente este ciclo de sesión HTTP. Para una unidad de prueba puedes construir `orionis.session.session.Session`, pero eso por sí solo no carga una cookie ni persiste datos.

```python
from orionis.session.contracts import ISession


def save_notice(session: ISession):
    session.flash("notice", "Saved")
    return "draft" in session.all()
```

## Elegir dónde guardar cada dato

| Necesidad | Mecanismo |
| --- | --- |
| Compartir información durante una sola petición | `request.state`. |
| Recordar una preferencia entre peticiones del navegador | `ISession.put()` y `ISession.get()`. |
| Mostrar un aviso o repoblar un formulario tras una redirección | Datos flash y helpers de formularios. |
| Conservar información de negocio de forma permanente | Tu base de datos o servicio de dominio. |
| Identificar al usuario autenticado | Los guards y servicios de autenticación. |

Guarda valores pequeños compatibles con el driver: strings, números, booleanos, listas y diccionarios simples. Evita contraseñas, secretos y modelos ORM completos. La sesión no cifra automáticamente cada payload y `all()` también incluye datos internos: no devuelvas todo su contenido al cliente.

## Diagnosticar el primer ejemplo

| Problema | Qué comprobar |
| --- | --- |
| 404 en `/preferences/theme` | Se guardó el bloque en `routes/web.py`, ese archivo está registrado y el proceso cargó los cambios. |
| Error al encontrar `preferences.theme` | Existe `resources/views/preferences/theme.html` y el directorio está en la configuración de vistas. |
| POST 419 | La cookie y el CSRF pertenecen al mismo navegador; se envió el campo generado; el host no cambió. Una cookie Secure necesita el contexto HTTPS que exija el cliente. |
| Siempre vuelve a `system` | El cliente conserva y reenvía la cookie y el proceso usa el mismo almacén y ruta. Revisa permisos del directorio, caducidad y selección de driver. |
| El aviso desaparece antes de verlo | Otra petición WEB pudo cargar la sesión; el flash dura hasta el siguiente avance, no hasta una lectura específica. |
| `ISession` no está disponible | La llamada está dentro de una ruta WEB normal y su scope; no es API, `.public`, arranque o una tarea posterior. |

Continúa con estas guías:

- [Datos y formularios flash](/es/sessions/state-and-flash): operaciones públicas, acceso por DI/fachada/Request y formularios completos.
- [Almacenamiento](/es/sessions/stores-and-concurrency): configurar drivers, preparar SQL y comprobar qué ocurre entre procesos y peticiones concurrentes.
- [Configuración y ciclo de vida](/es/sessions/configuration-and-security): las dieciséis opciones, cookies, caducidad, renovación, rotación e invalidación.
