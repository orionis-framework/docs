---
title: "Validación en controladores y respuestas"
description: "Construye y prueba validación JSON y de formularios, distingue entrada de salida y comprende los errores HTTP reales."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Un parámetro de acción HTTP anotado con una clase `Schema` concreta significa: leer `Request.data()`, esperar al validador y llamar a la acción con la instancia tipada. Una entrada inválida impide ejecutar esa acción. Un `Schema` devuelto directamente se comprueba por separado como salida.

## Un controlador con schemas de entrada y salida

Comienza con la [aplicación actual](/es/validation#validation-demo) y el entorno instalado compatible con esta API. Conserva su bootstrap y los registros de rutas API/WEB existentes. El ejercicio muestra datos ficticios: no necesita modelo de usuario, tabla, migración ni login. Crea los directorios indicados si faltan.

Guarda este módulo completo en `app/http/schemas/profile_schema.py`:

<a id="schema-de-entrada"></a>

<a id="schema-de-salida"></a>

```python
"""Declare separate JSON, form and output contracts for profile previews."""

from orionis.schemas import Schema
from orionis.schemas.constraints import Email, GreaterThanOrEqual, MaxLength, MinLength
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Coerce


class CreateProfileSchema(Schema, forbid_unknown_fields=True):
    """Accept a strict JSON profile without creating an account."""

    name: Field[str, MinLength(2, message="Name is too short."), MaxLength(80)]
    email: Field[str, Email(message="Use a valid email address.")]
    age: Field[int, GreaterThanOrEqual(18, message="Age must be at least 18.")]


class ProfileFormSchema(Schema):
    """Convert text form values while ignoring transport-only fields."""

    name: Field[str, MinLength(2, message="Name is too short."), MaxLength(80)]
    email: Field[str, Email(message="Use a valid email address.")]
    age: Field[int, Coerce(), GreaterThanOrEqual(18, message="Age must be at least 18.")]


class ProfileOutput(Schema):
    """Publish only the fields selected for this demonstration."""

    name: str
    email: str
    age: Field[int, GreaterThanOrEqual(18)]
```

`CreateProfileSchema` rechaza expresamente claves JSON desconocidas. `ProfileFormSchema` convierte `age`, porque los valores de formulario llegan como cadenas. Conserva la política predeterminada de campos desconocidos para no tratar `_csrf` como un dato del dominio. Solo los campos declarados llegan a la acción; no uses los descartados como permisos ni asignes masivamente una petición sin validar.

<a id="acción-del-controlador"></a>

Crea `app/http/controllers/profile_validation_controller.py`:

```python
"""Preview validated profile data through the HTTP application boundary."""

from app.http.schemas.profile_schema import CreateProfileSchema, ProfileFormSchema, ProfileOutput
from orionis.http import HTMLResponse, Request, Response, response
from orionis.http.base import BaseController
from orionis.schemas.validator import Schema as Validator
from orionis.support.facades import View


class ProfileValidationController(BaseController):
    """Demonstrate injected input, explicit input and browser form validation."""

    async def preview(self, payload: CreateProfileSchema) -> ProfileOutput:
        """Return the validated JSON profile through the output contract.

        Parameters
        ----------
        payload : CreateProfileSchema
            Body validated before this action is called.

        Returns
        -------
        ProfileOutput
            Selected fields checked again as HTTP output.
        """
        return ProfileOutput(name=payload.name, email=payload.email, age=payload.age)

    async def explicit(self, request: Request) -> ProfileOutput:
        """Read and validate the body explicitly before producing output.

        Parameters
        ----------
        request : Request
            Active request supplying the decoded body.

        Returns
        -------
        ProfileOutput
            Selected validated fields.
        """
        payload = await Validator.validate(await request.data(), CreateProfileSchema)
        return ProfileOutput(name=payload.name, email=payload.email, age=payload.age)

    async def form(self) -> HTMLResponse:
        """Render the form with session-backed errors and previous input.

        Returns
        -------
        HTMLResponse
            Form page excluded from shared caches.
        """
        return await View.make(
            "validation.profile", headers={"Cache-Control": "no-store, private"},
        )

    async def submit(self, payload: ProfileFormSchema) -> Response:
        """Redirect after validating text form values without saving an account.

        Parameters
        ----------
        payload : ProfileFormSchema
            Form data converted and validated before invocation.

        Returns
        -------
        Response
            Redirect with a non-sensitive success notice.
        """
        result = response.redirect("/validation/profile", status_code=303)
        result.withFlash("notice", f"Profile accepted for {payload.name}.")
        result.setHeader("Cache-Control", "no-store, private")
        return result
```

Añade a `routes/api.py`, manteniendo los registros existentes:

```python
"""Register local API profile validation demonstrations."""

from app.http.controllers.profile_validation_controller import ProfileValidationController
from orionis.support.facades import Route


Route.post("/api/validation/profiles", [ProfileValidationController, "preview"])
Route.post("/api/validation/profiles/explicit", [ProfileValidationController, "explicit"])
```

Estas declaraciones incluyen `/api` explícitamente. Las URL públicas son **`/api/validation/profiles`** y `/api/validation/profiles/explicit`. Ubicar una ruta en `routes/api.py` selecciona el tratamiento API; no añade un prefijo URL. Si un grupo existente ya aporta `/api`, evita duplicarlo. Mantén disponibles en ejecución las anotaciones que necesita la inyección.

<a id="cómo-se-valida-el-parámetro"></a>

<a id="de-dónde-proceden-los-datos"></a>

## Cómo llega la petición al schema

El pipeline decodifica el cuerpo antes de convertir el schema. No incorpora automáticamente parámetros URL, query string, cabeceras ni cookies. Para validar una query, obtén sus datos mediante `Request` y llama explícitamente al validador con el contrato previsto.

| Entrada | Comportamiento |
| --- | --- |
| Objeto JSON con `Content-Type: application/json` | Conserva los tipos escalares JSON. `age: 36` pasa; `age: "36"` falla con el schema JSON estricto. |
| Formulario URL-encoded | Los valores son cadenas. Marca únicamente las conversiones deseadas con `Coerce()`. |
| Formulario multipart | El texto llega como cadena y las partes subidas como `UploadedFile`. Los nombres repetidos se convierten en listas, por lo que un `age` repetido no satisface un campo entero escalar. |
| Array/escalar/null JSON | No es un mapping para `Request.data()`; la lectura puede fallar antes de validar el schema. |
| Cuerpo incompatible o malformado | Sigue los errores del lector; no todo fallo de decodificación es un error de campo `422`. |

`Request.data()` selecciona tipos MIME exactos admitidos. Para un tipo vendor `+json` o un array raíz, elige `request.json()` explícitamente y valida los datos obtenidos. Consulta los [lectores de petición](/es/http/requests).

Las reglas de archivos se declaran sobre campos que reciben uploads; no convierten el nombre de un archivo en un archivo real. Consulta la [referencia de archivos e imágenes](/es/validation/constraints-and-reference) para declaraciones y ejemplos multipart completos. La petición HTTP es propietaria de los temporales: espera a guardar una copia duradera antes de su limpieza y no retengas el upload prestado en un job persistente.

Para un objeto JSON con un tipo MIME de proveedor, valida el cuerpo decodificado en la acción.

```python
data = await request.json()
profile = await Validator.validate(data, CreateProfileSchema)
print(profile.name)
```

<a id="registrar-y-probar-la-ruta"></a>

## Ejecutar la API de principio a fin

**Comprobación HTTP opcional.** Usa el origen, servidor y credenciales actuales. Solo si el servidor está detenido, la siguiente invocación ilustra un arranque local; no abras otra instancia ni cambies el puerto o TLS. Los clientes usan un origen de muestra que debes sustituir por el existente.

En una terminal, desde la raíz de la aplicación:

```shell
uv run orionis serve --host 127.0.0.1 --port 8000
```

Crea `app/console/commands/docs_try_validation_http_command.py` y ejecútalo desde una segunda terminal:

```python
"""Check profile input and response validation over real HTTP."""

import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from orionis.console.base import BaseCommand
from asyncio import to_thread


def send(path: str, payload: dict[str, object]) -> tuple[int, object]:
    """Send one JSON object and decode the success or error response.

    Parameters
    ----------
    path : str
        API path on the local demonstration server.
    payload : dict[str, object]
        Synthetic data supplied to the endpoint.

    Returns
    -------
    tuple[int, object]
        HTTP status and decoded response body.
    """
    request = Request(
        "http://127.0.0.1:8000" + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        # Open only requests below the configured fixed HTTP(S) application origin.
        result = urlopen(request, timeout=10)  # noqa: S310
    except HTTPError as error:
        result = error
    with result:
        return result.status, json.loads(result.read())


def main() -> None:
    """Print observable results for valid, invalid and strict JSON input.

    Returns
    -------
    None
        Print statuses and rule codes without depending on summary ordering.
    """
    valid = {"name": "Ada", "email": "ada@example.com", "age": 36}
    for endpoint in ("/api/validation/profiles", "/api/validation/profiles/explicit"):
        status, body = send(endpoint, valid)
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"valid={status}:{body == valid}")  # noqa: T201
    status, body = send(
        "/api/validation/profiles",
        {"name": "x", "email": "bad", "age": 17},
    )
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"invalid={status}")  # noqa: T201
    if not isinstance(body, dict) or not isinstance(body.get("errors"), dict):
        message = "Expected a structured validation error."
        # Treat an invalid server JSON response as the documented value-validation
        # error.
        raise ValueError(message)  # noqa: TRY004
    for field, failures in sorted(body["errors"].items()):
        # Print only synthetic demonstration results through the CLI output stream.
        print(f"{field}={','.join(item['rule'] for item in failures)}")  # noqa: T201
    status, _body = send("/api/validation/profiles", {**valid, "age": "36"})
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"string_age={status}")  # noqa: T201
    status, _body = send("/api/validation/profiles", {**valid, "role": "admin"})
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"unknown_field={status}")  # noqa: T201


class DocsTryValidationHttpCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-validation-http"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        await to_thread(main)
        return 0
```

```shell
uv run orionis docs:try-validation-http
```

```text
valid=200:True
valid=200:True
invalid=422
age=ge
email=email
name=min_length
string_age=422
unknown_field=422
```

El cliente utiliza únicamente la biblioteca estándar de Python. Comprueba códigos de regla sin asumir el orden del mensaje resumen. Las llamadas correctas demuestran inyección y validación explícita con el mismo contrato. Enviar `?age=36` no completa un campo que falta en el cuerpo.

<a id="errores-de-validación-http"></a>

## Respuestas predeterminadas de errores

| Contexto | Resultado predeterminado del fallo de schema |
| --- | --- |
| Ruta API | JSON `422` con `message` y `errors` agrupados. |
| WEB con `Accept: application/json` o `X-Requested-With: XMLHttpRequest` | La misma estructura JSON `422`. |
| Formulario WEB ordinario | Redirección `302` con errores y entrada anterior filtrada en flash de la sesión. |
| Schema de salida devuelto directamente e inválido | Error de servidor `500`, no `422` de entrada ni redirección del formulario. |

`Content-Type` describe el cuerpo enviado; `Accept` solicita una representación de respuesta. Enviar solo `Content-Type: application/json` no pide JSON en WEB. El contexto API selecciona su respuesta JSON por separado.

La redirección prioriza la URL anterior de sesión, luego un `Referer` local/del mismo origen permitido y, por último, la URL actual. El validador lanza una excepción; la capa HTTP decide esa respuesta. Un middleware o handler personalizado puede cambiar la política.

<a id="convertir-un-campo-numérico-de-formulario"></a>

<a id="form-field-coercion"></a>

## Formulario de navegador completo

Añade a `routes/web.py`. Mantén el middleware WEB ordinario de sesión y CSRF; no marques estas rutas `.public()` para omitirlo.

```python
"""Register the session-backed browser profile form."""

from app.http.controllers.profile_validation_controller import ProfileValidationController
from orionis.support.facades import Route


Route.get("/validation/profile", [ProfileValidationController, "form"])
Route.post("/api/validation/profile", [ProfileValidationController, "submit"])
```

Conserva el driver de sesiones y la política de cookies de tu aplicación. Usa su origen actual y HTTPS cuando la cookie Secure lo requiera; este formulario no necesita otro almacén ni nombre de cookie.

Crea `resources/views/validation/profile.html`:

```jinja
<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Profile validation</title></head>
<body>
  <h1>Profile validation</h1>
  {% if flash("notice") %}<p role="status">{{ flash("notice") }}</p>{% endif %}
  {% if errors.any() %}
    <ul role="alert">
    {% for field, messages in errors.all().items() %}
      {% for message in messages %}<li>{{ field }}: {{ message }}</li>{% endfor %}
    {% endfor %}
    </ul>
  {% endif %}
  <form method="post" action="/validation/profile">
    {% csrf %}
    <label for="name">Name</label>
    <input id="name" name="name" maxlength="80" value="{{ old('name', '') }}">
    <label for="email">Email</label>
    <input id="email" name="email" value="{{ old('email', '') }}">
    <label for="age">Age</label>
    <input id="age" name="age" value="{{ old('age', '') }}">
    <button type="submit">Validate</button>
  </form>
</body>
</html>
```

1. Abre `http://127.0.0.1:8000/validation/profile`. El GET prepara sesión/CSRF y genera el token oculto.
2. Envía `x`, `bad` y `17`. La respuesta redirige con `302`; el GET muestra los tres errores y los valores enviados.
3. Recarga otra vez: el request anterior que cargó la sesión ya consumió errores/entrada flash.
4. Envía `Ada`, `ada@example.com` y `36`. La cadena `"36"` se convierte explícitamente; el envío devuelve `303` y el GET muestra el aviso de éxito. Solo se comprueban datos; no se guarda un perfil.
5. Un POST sin el par token/cookie CSRF falla con `419` antes del schema. Pedir JSON con un par válido convierte los datos WEB inválidos en `422` en lugar de redirigir.

El HTML limita las comprobaciones del navegador para poder observar las del servidor. El filtro de entrada anterior elimina solo algunos nombres de credenciales/CSRF de primer nivel; no es un limpiador recursivo ni una lista de campos permitidos. Define una allowlist propia si retienes otros campos sensibles. Una llamada AJAX sobre WEB con sesión también puede consumir flash; consulta [formularios y sesiones](/es/sessions/state-and-flash).

La ruta siguiente desactiva explícitamente el acceso público. Aplica la opción al declarar la ruta, sin registrar otra copia.

```python
Route.get("/profile-form", [ProfileValidationController, "form"]).public(enabled=False)
```

## Devolver schemas y validar la salida

El valor real determina la comprobación:

| Valor devuelto | Validación automática de schema |
| --- | --- |
| Instancia `Schema`, incluso sin anotación de retorno | Sí, incluidas instancias modificadas, valores por defecto, hijos y reglas. |
| `dict` con anotación que nombra un Schema | La anotación sola no lo convierte. |
| `response.schema(result, status_code=201)` | Sí, si devuelves directamente la misma instancia. Una salida inválida produce `500` antes de aplicar las opciones. |
| `JSONResponse(schema)` u otra respuesta construida | No activa la validación de Schema directo; ya es una respuesta. |
| Lista/diccionario arbitrario con un Schema dentro | HTTP no busca schemas recursivamente en contenedores arbitrarios de retorno. Usa un Schema de salida raíz cuando proceda. |

Para observarlo en local, crea `app/http/controllers/stock_validation_controller.py`:

```python
"""Compare direct schema output with already constructed responses."""

from orionis.http import JSONResponse, response
from orionis.http.base import BaseController
from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThanOrEqual
from orionis.schemas.fields import Field


class StockOutput(Schema):
    """Require a nonnegative stock quantity at a validation boundary."""

    quantity: Field[int, GreaterThanOrEqual(0)]


class StockValidationController(BaseController):
    """Expose synthetic output cases for this local demonstration."""

    async def valid(self) -> StockOutput:
        """Return a valid directly checked schema.

        Returns
        -------
        StockOutput
            Positive stock quantity.
        """
        return StockOutput(quantity=5)

    async def created(self) -> StockOutput:
        """Show how a creation endpoint can return validated JSON with HTTP 201."""
        return response.schema(
            StockOutput(quantity=5),
            status_code=201,
            headers={"X-Stock-Source": "demo"},
        )

    async def invalid(self) -> StockOutput:
        """Return an invalid schema to demonstrate a server-side failure.

        Returns
        -------
        StockOutput
            Deliberately invalid demonstration value.
        """
        return StockOutput(quantity=-1)

    async def wrapped(self) -> JSONResponse:
        """Serialize without activating the direct-schema output validator.

        Returns
        -------
        JSONResponse
            Response demonstrating the explicit-response boundary.
        """
        return JSONResponse(StockOutput(quantity=-1))
```

Añade estas rutas del ejercicio local a `routes/api.py`:

```python
"""Register synthetic output cases only in the local learning application."""

from app.http.controllers.stock_validation_controller import StockValidationController
from orionis.support.facades import Route


Route.get("/api/validation/stock", [StockValidationController, "valid"])
Route.post("/api/validation/stock", [StockValidationController, "created"])
Route.get("/api/validation/stock/invalid", [StockValidationController, "invalid"])
Route.get("/api/validation/stock/wrapped", [StockValidationController, "wrapped"])
```

| GET | Resultado |
| --- | --- |
| `/api/validation/stock` | `200`, `{"quantity":5}`. |
| `/api/validation/stock/invalid` | `500`: una salida inválida es un fallo de aplicación. |
| `/api/validation/stock/wrapped` | `200`, `{"quantity":-1}`: serializar no equivale a validar. |

Envía un POST a la misma ruta para comprobar la respuesta personalizada. Con el servidor local en el puerto 8000, ejecuta este comando.

```shell
curl -i -X POST http://127.0.0.1:8000/api/validation/stock
```

Recibirás `201`, la cabecera `X-Stock-Source: demo` y `{"quantity":5}`. Este ejemplo no guarda existencias. El [método `response.schema()`](/es/http/responses) se ejecuta de forma síncrona dentro de la petición HTTP. Conserva la instancia para validarla. Si falla la validación, el kernel descarta el estado, las cabeceras y cualquier tarea `background`. Mantén los endpoints deliberadamente inválidos en local.

Devolver el mismo Schema de entrada ejecuta sus reglas tanto en entrada como en salida. Un contrato de salida separado evita repetir consultas y ayuda a no publicar campos como hashes de contraseñas. Las reglas no deben realizar escrituras como efectos secundarios.

<a id="validacion-manual-como-alternativa"></a>
<a id="validacion-explicita-con-request"></a>
<a id="validación-explícita-con-request"></a>
<a id="servicios-y-otras-fuentes-de-datos"></a>

<a id="schema-o-request"></a>

<a id="servicios-y-otros-medios-de-entrada"></a>

## Validación manual como alternativa

La acción `explicit()` demuestra de principio a fin lectura y validación manuales. Recibir solo `Request` no valida nada. Si necesitas cabeceras/cookies junto al cuerpo ya validado, declara `payload: CreateProfileSchema` y `request: Request`; evita repetir la validación.

Para importaciones, jobs o adaptadores externos, obtén los datos explícitamente y espera `Validator.validate(data, YourSchema)` en el contexto asíncrono del llamador. Una llamada Python directa no activa el binding HTTP del contenedor. Continúa con [MCP, Realtime y otras integraciones](/es/validation/integrations).
