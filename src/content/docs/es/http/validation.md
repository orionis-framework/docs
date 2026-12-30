---
title: "Validación HTTP con schemas"
description: "Valida el cuerpo HTTP mediante inyección o lectura explícita y comprende la validación de salida y los errores API y WEB en Orionis."
editUrl: true
lastUpdated: false
---

Los schemas describen los campos, tipos y reglas que acepta un payload. En Orionis, el contenedor puede inyectar un schema validado en una función de ruta o acción de controlador. El kernel también valida una instancia de `Schema` devuelta directamente como respuesta.

Esta página desarrolla el flujo HTTP. La [guía de Validación](/es/validation) cubre la declaración de schemas, el generador CLI y las reglas. Las integraciones de [MCP y Realtime](/es/validation/integrations) eligen sus propias fuentes de datos y respuestas de protocolo.

## Recibir datos validados

Anota el parámetro con una clase concreta de `Schema`, sin valor predeterminado. El contenedor obtiene `await request.data()` y ejecuta `await Validator.validate(data, ProfileInput)`, donde `Validator` es el alias de `Schema` de `orionis.schemas.validator`. Sólo invoca la acción si la validación termina correctamente.

Coloca este ejemplo en el archivo de rutas API registrado en `bootstrap/app.py`, normalmente `routes/api.py`. Mantén los tipos de los parámetros disponibles en ejecución para que el contenedor pueda resolverlos.

```python
from orionis.http.base import BaseController
from orionis.schemas import Schema
from orionis.schemas.constraints import MinLength
from orionis.schemas.fields import Field
from orionis.support.facades import Route


class ProfileInput(Schema, forbid_unknown_fields=True):
    """Declare the accepted profile fields."""

    name: Field[str, MinLength(2, message="Use at least two characters.")]


class ProfileOutput(Schema):
    """Declare the profile fields returned to the client."""

    name: str


class ProfileController(BaseController):
    """Handle profile previews with validated input and output."""

    async def __call__(self, payload: ProfileInput) -> ProfileOutput:
        """Return the validated profile name.

        Parameters
        ----------
        payload : ProfileInput
            Body validated and supplied by the container.

        Returns
        -------
        ProfileOutput
            Profile validated by the HTTP kernel before JSON serialization.
        """
        return ProfileOutput(name=payload.name)


Route.post("/profiles", ProfileController)
```

El proceso HTTP existente invoca esta acción tras tu recarga habitual del código. Como comprobación opcional, envía la petición siguiente a su endpoint `/profiles`, sustituyendo el origen local ilustrativo por el origen actual y prefijo de despliegue de tu aplicación.

```bash
curl -X POST http://127.0.0.1:8000/profiles -H "Content-Type: application/json" --data-raw '{"name":"Ada"}'
```

La respuesta es JSON `{"name":"Ada"}` con estado `200`. Cambia el nombre a `"A"` para producir un error `422` cuya entrada `errors.name` contiene `rule="min_length"` y `message="Use at least two characters."`. Un campo obligatorio ausente o un tipo incorrecto también impide invocar la acción. En PowerShell, utiliza `curl.exe` si `curl` es un alias de otro comando.

El ejemplo utiliza `forbid_unknown_fields=True` para rechazar campos adicionales. Los schemas ignoran esos campos por defecto. Un tipo nullable permite `None`; para permitir omitir el campo debes declarar también un valor predeterminado.

La inyección utiliza exclusivamente el **cuerpo**. Query string, parámetros de ruta y cabeceras se consultan mediante `Request` y se validan por separado cuando corresponda. Una anotación de schema sin entrada de cuerpo válida tampoco transforma automáticamente una consulta GET en un payload.

### Formatos y coerción

La inyección hereda los formatos y límites de `request.data()`.

| Tipo de cuerpo | Entrada para el schema |
| --- | --- |
| `application/json` | Objeto JSON con campos por nombre. |
| `application/msgpack` | Mapa MessagePack. |
| `application/x-www-form-urlencoded` | Strings y listas para campos repetidos. |
| `multipart/form-data` | Strings y objetos `UploadedFile`, con listas para nombres repetidos. |

Los campos son estrictos salvo que estén dentro del alcance de `Coerce()`. Un campo `int` recibe un error si el formulario entrega `"36"` y no se autorizó esa conversión. Un marcador en una colección o schema padre extiende la coerción a sus valores descendientes. Consulta [coerción de campos](/es/validation/declaring-schemas#field-coercion) y [formularios tipados](/es/validation/controllers-and-http#form-field-coercion).

`data()` reconoce esos media types exactos. Para JSON con sufijo `+json`, un array u otro formato, selecciona un lector adecuado y utiliza validación explícita. Consulta [Request y payloads](/es/http/requests) para los contratos de lectura.

## Validar explícitamente

La validación explícita permite elegir el lector y los datos que recibe el validador. Añade este handler después de las declaraciones `ProfileInput` y `ProfileOutput` del ejemplo anterior, en el mismo archivo de rutas.

```python
from orionis.http import Request
from orionis.schemas.validator import Schema as Validator


async def preview_profile_json(request: Request) -> ProfileOutput:
    """Validate a JSON profile using the selected body reader.

    Parameters
    ----------
    request : Request
        Current HTTP request.

    Returns
    -------
    ProfileOutput
        Profile populated from the validated body.
    """
    payload = await Validator.validate(await request.json(), ProfileInput)
    return ProfileOutput(name=payload.name)


Route.post("/profiles/json", preview_profile_json)
```

```bash
curl -X POST http://127.0.0.1:8000/profiles/json -H "Content-Type: application/vnd.example+json" --data-raw '{"name":"Ada"}'
```

`json()` admite ese sufijo y el validador comprueba el objeto decodificado. Espera siempre `Validator.validate(...)`, incluidas las reglas sin I/O. Construir `ProfileInput(...)` directamente confía en los argumentos suministrados y omite ese flujo de validación de entrada.

Una `ValidationException` no capturada utiliza el tratamiento HTTP descrito a continuación. Si la capturas para construir una respuesta propia, consulta `errors` y `failures` o llama a `error()`, y conserva una política de respuesta consistente. Consulta [errores de validación](/es/validation/validation-and-errors).

Si tu API gestiona los errores de campos de forma local, devuelve los detalles de validación con estado 422.

```python
from orionis.http import response
from orionis.schemas.exceptions.validation import ValidationException

async def update_profile(request):
    try:
        profile = await Validator.validate(await request.data(), ProfileInput)
    except ValidationException as exc:
        return response.json(exc.error(), status_code=422)
    return response.schema(profile)
```

## Devolver un schema

El kernel valida los tipos, restricciones y reglas de una instancia de `Schema` devuelta directamente antes de serializarla como JSON con estado `200`. También revalida instancias mutadas y schemas anidados. Para personalizar el estado y conservar estas comprobaciones, usa [`return response.schema(result, status_code=201)`](/es/http/responses#validated-response).

La comprobación depende del objeto devuelto. Una anotación `-> ProfileOutput` por sí sola no convierte un diccionario en ese schema. Envolver la instancia en `JSONResponse` o `response.json(...)` utiliza la respuesta ya construida y omite esa validación automática. Usa una instancia de schema como resultado directo cuando necesites ese contrato de salida.

### Errores de entrada, lectura y salida

Los siguientes resultados describen el manejo incorporado con las políticas HTTP predeterminadas.

| Situación | Respuesta |
| --- | --- |
| `ValidationException` de entrada en API | JSON `422`, con `message` y `errors`, agrupados por campo en listas de objetos `{rule, message}`. |
| Error de validación en WEB con `Accept` JSON o `X-Requested-With: XMLHttpRequest` | JSON `422`. |
| Error de validación en WEB ordinario, dentro de su pipeline de sesión | Redirección `302` con errores y entrada anterior filtrada en la sesión. |
| Instancia de schema de salida inválida | Error de servidor `500`. |
| Límite de cuerpo, buffer o multipart superado | `413`. |
| Tipo de contenido incompatible con el lector | `415`. |

Los errores de lectura son distintos de los fallos por campos. Un JSON mal formado produce `ValueError` en `json()` o `data()` y un JSON no objeto produce `TypeError` en `data()`. Esas excepciones siguen el manejo general y necesitan tratamiento específico si el endpoint debe responder `400`. Consulta [errores de lectura](/es/http/requests#errores-de-lectura-y-validación).

En WEB, el destino de la redirección procede del historial de sesión, un referrer local o del mismo origen, o la URL actual. `withInput()` filtra los nombres sensibles estándar. En formularios multipart, selecciona campos de texto serializables al construir la entrada anterior en una respuesta de error propia. Los archivos pertenecen a la petición y deben enviarse otra vez o recuperarse de una copia persistida por la aplicación. Utiliza los errores y helpers de formulario documentados en [integración con controladores](/es/validation/controllers-and-http).

Las políticas de endpoint y el manejador de excepciones de la aplicación pueden personalizar los resultados anteriores. Consulta [errores HTTP](/es/http/exceptions) y [respuestas](/es/http/responses).

En una acción WEB con sesión, conserva solo el nombre público para el siguiente formulario.

```python
def edit_again(name):
    return response.redirect("/profile/edit").withInput({"name": name})
```

## Guía completa de Validación

- [Funcionamiento y arquitectura](/es/validation) explica schemas, restricciones, reglas y ejecución asíncrona.
- [Declaración y generador CLI](/es/validation/declaring-schemas) cubre `make:http-schema`, campos, valores predeterminados y metadatos.
- [Integraciones y puntos de entrada](/es/validation/integrations) presenta HTTP, MCP, Realtime, WebSockets y servicios.
- [Todas las restricciones y reglas nativas](/es/validation/constraints-and-reference) detalla firmas y ejemplos.
- [Reglas personalizadas](/es/validation/application-rules) define comprobaciones propias, incluidas operaciones con I/O asíncrono.
- [Errores de validación](/es/validation/validation-and-errors) documenta mensajes y fallos por campo.
- [Controladores y respuestas](/es/validation/controllers-and-http) amplía la inyección, la validación de salida y los errores API/WEB.

Para las APIs HTTP complementarias, consulta [controladores](/es/http/controllers), [Request y payloads](/es/http/requests) y [respuestas](/es/http/responses).
