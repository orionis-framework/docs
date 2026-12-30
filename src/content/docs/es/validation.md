---
title: "Schemas y validación"
description: "Comprende los schemas tipados, ejecuta una validación completa y distingue conversión, restricciones, reglas de aplicación y respuestas del transporte."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Un schema de validación describe los datos que acepta la aplicación: nombres de campos, tipos, valores obligatorios y condiciones adicionales. `Schema` construye ese registro sobre `msgspec.Struct`; la validación asíncrona devuelve una instancia tipada o lanza `ValidationException` con fallos estructurados. Es distinto de un esquema de base de datos o una migración.

La validación no guarda registros, autentica ni autoriza al solicitante. Comprueba el contrato de datos declarado. Integra primero el schema en tu controlador actual; las comprobaciones CLI posteriores son opcionales. El [recorrido HTTP](/es/validation/controllers-and-http) amplía el ejemplo con formularios, respuestas y CSRF; las [integraciones MCP y Realtime](/es/validation/integrations) explican otros transportes.

## Vocabulario antes de empezar

| Término | Significado en esta guía |
| --- | --- |
| Payload | Datos recibidos de un cuerpo HTTP, mensaje decodificado, importación u otra fuente. |
| Schema | Clase que declara el registro admitido y sus campos. |
| Campo | Atributo tipado; `Field[T, ...]` adjunta metadatos al tipo. |
| Constraint | Restricción estructural, como una longitud mínima o un número positivo. |
| Regla | Condición ejecutable comprobada después de la conversión, como `Email()` o una consulta SQL. |
| Coerción | Permiso explícito para convertir determinadas representaciones, como `"2"` en `2`. |
| Fallo | Ruta del campo, código de regla y mensaje que describen un valor rechazado. |

`Schema(...)` construye un registro con valores que el programa ya considera de confianza. **No** ejecuta el proceso completo de validación. Del mismo modo, `toDict()` convierte la estructura del registro en un diccionario; no valida ni lo codifica automáticamente como JSON.

<a id="validation-demo"></a>

<a id="preparar-el-proyecto-del-ejemplo"></a>

## Usar el proyecto actual

Trabaja dentro de la aplicación actual, con su versión instalada de Orionis, lockfile, entorno y rutas registradas. El controlador previsualiza datos sintéticos sin cambios de base de datos; el comando opcional comprueba los mismos contratos sin HTTP.

## Validar el body en un controlador existente

Añade estos campos a un schema de tu aplicación, o guarda `app/http/schemas/order_input.py` si no existe uno equivalente. No necesitas cuentas, tablas ni migraciones para previsualizar un pedido:

```python
"""Declare the order preview accepted by the existing application."""

from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThan, MaxLength, MinLength
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Coerce
from orionis.schemas.rules import Email


class OrderInput(Schema, forbid_unknown_fields=True):
    """Describe an order preview and reject undeclared fields.

    Attributes
    ----------
    product : str
        Product name containing between 2 and 80 characters.
    quantity : int
        Positive quantity accepting explicitly coercible input.
    email : str
        Syntactically valid email for this synthetic preview.
    gift_wrap : bool
        Optional wrapping preference, defaulting to false.
    """

    product: Field[
        str,
        MinLength(2, message="Product must contain at least 2 characters."),
        MaxLength(80),
    ]
    quantity: Field[int, Coerce(), GreaterThan(0, message="Quantity must be positive.")]
    email: Field[str, Email(message="Enter a valid email.")]
    gift_wrap: bool = False
```

Integra la acción en tu controlador de pedidos o guarda `app/http/controllers/order_preview_controller.py`:

```python
"""Validate order previews through the existing application's HTTP pipeline."""

from app.http.schemas.order_input import OrderInput
from orionis.http import JSONResponse
from orionis.http.base import BaseController


class OrderPreviewController(BaseController):
    """Preview validated order data without persisting a purchase."""

    async def preview(self, order: OrderInput) -> JSONResponse:
        """Return only the fields accepted by the request schema.

        Parameters
        ----------
        order : OrderInput
            Request body converted and validated before action invocation.

        Returns
        -------
        JSONResponse
            Typed preview data without creating an order or account.
        """
        return JSONResponse({"order": order.toDict()})
```

Añade la ruta al archivo API que tu bootstrap ya carga, conservando sus grupos y controles de acceso. El prefijo `/api` es explícito; no lo repitas si ya viene del grupo:

```python
"""Append the preview action to the application's existing API routes."""

from app.http.controllers.order_preview_controller import OrderPreviewController
from orionis.support.facades import Route


Route.post("/api/validation/order-preview", [OrderPreviewController, "preview"])
```

El contenedor valida el body antes de invocar `preview()`. Desde el cliente que ya usa tu aplicación, envía `POST /api/validation/order-preview` con `Content-Type: application/json` y `{"product":"Notebook","quantity":"2","email":"ada@example.com"}`. Se devuelve `200` con `order.quantity` entero `2` y `gift_wrap: false`; un producto de un carácter, cantidad cero o email inválido produce `422` sin ejecutar la acción. Conserva el servidor, origen y credenciales existentes; la ruta solo previsualiza y no persiste un pedido. La sección siguiente explica cómo funciona, sin exigir ejecutar un comando.

## Cómo funciona

Distingue las dos importaciones de `Schema`:

| Importación | Responsabilidad |
| --- | --- |
| `from orionis.schemas import Schema` | Clase base para declarar registros. |
| `from orionis.schemas.validator import Schema as Validator` | Utilidad que expone `await Validator.validate(payload, ClaseSchema)`. |
| `from orionis.schemas.fields import Field` | Alias de `typing.Annotated`; utiliza corchetes, no `Field(default=...)`. |
| `orionis.schemas.constraints` | Restricciones nativas y reexportaciones de las reglas incluidas. |
| `orionis.schemas.rules` | Reglas ejecutables, separadas expresamente en este ejemplo. |
| `orionis.schemas.metadata` | Coerción, documentación y metadatos de errores de tipo. |

Pasa la **clase** del schema, no una instancia, como segundo argumento de `validate()`. Siempre lleva `await`, incluso sin I/O externo. El comando nativo utiliza el arranque de la aplicación; espera la validación directamente con `await` en su acción asíncrona.

```mermaid
flowchart TD
    accTitle: Validar un payload recibido
    accDescr: Prepara las coerciones declaradas, comprueba la estructura, espera las reglas y devuelve un registro tipado o fallos estructurados.
    A["Payload y clase del schema"] --> B["Preparar coerciones marcadas explícitamente"]
    B --> C["Comprobar tipos, campos obligatorios y restricciones"]
    C --> D["Esperar reglas en valores compatibles y schemas hijos"]
    D --> E{"¿Hay fallos?"}
    E -- Sí --> F["Lanzar ValidationException"]
    E -- No --> G["Devolver instancia validada"]
```

El diagrama muestra las fases públicas, no llamadas separadas que debas implementar. La entrada inválida también recibe una inspección detallada por campos: otros campos y elementos compatibles pueden ejecutar sus reglas aunque un valor no se pueda convertir. El validador acumula fallos sin tratar valores ausentes o incompatibles como entradas válidas para las reglas. Una API asíncrona no implica ejecutar todas las reglas en paralelo.

### Conversión y errores

La conversión es estricta por defecto. Por ejemplo, un `int` sin marcar no admite `"2"`, mientras que tipos como fechas o UUID aceptan sus representaciones codificadas nativas. [`Coerce()`](/es/validation/declaring-schemas#field-coercion) habilita selectivamente conversiones compatibles; no recorta contraseñas, trunca números ni flexibiliza todos los campos. El orden de los metadatos no cambia las fases de validación.

`errors[ruta]` contiene una lista de objetos `{rule, message}`. Utiliza códigos estables como `gt` o `email` para la lógica del cliente; no analices el resumen ni presupongas un solo fallo por campo. Los errores anidados conservan rutas como `contacts[0].email`. Un fallo raíz puede usar una ruta vacía. La [guía de errores](/es/validation/validation-and-errors) explica `failure`, `failures`, `errors`, mensajes personalizados y revalidación.

`toDict()` utiliza nombres de atributos Python y conserva valores nativos como fechas y decimales. Es distinto de convertir nombres del formato de intercambio o serializar JSON. El `json.dumps()` explícito de este ejercicio funciona porque estos valores concretos son compatibles con JSON. Consulta [declaración de schemas](/es/validation/declaring-schemas) para aliases, defaults, campos anulables y registros anidados.

## Primer schema en un controlador

Para un ejemplo HTTP completo, sigue [validación de entradas y salidas](/es/validation/controllers-and-http). Incluye cada schema, controlador, ruta y petición, además de un formulario HTML con CSRF y errores flash. Cargar `routes/api.py` selecciona el comportamiento API, no un prefijo automático de URL. La ruta registrada y cualquier prefijo de grupo configurado expresamente determinan la URL pública.

Un schema inyectado valida el cuerpo HTTP antes de ejecutar la acción. Una instancia `Schema` devuelta directamente se valida antes de la salida JSON automática. Una anotación de retorno no convierte por sí sola un diccionario en schema y envolver datos expresamente en `JSONResponse` no activa esa comprobación automática de salida. Los errores de entrada y de salida del servidor tienen consecuencias distintas en el transporte.

## Recorrido de la guía

1. [Declarar schemas y convertir datos](/es/validation/declaring-schemas): generador, tipos, aliases, campos obligatorios, defaults, anidación y coerción explícita.
2. [Schemas en HTTP, MCP y Realtime](/es/validation/integrations): fuente real de datos y frontera de validación de cada adaptador.
3. [Constraints, metadatos y referencia](/es/validation/constraints-and-reference): cada restricción y regla nativa, con casos aceptados/rechazados y requisitos.
4. [Reglas de aplicación y validación con I/O](/es/validation/application-rules): reglas asíncronas propias, campos hermanos, consultas SQL y propiedad de recursos.
5. [Validación, errores e integración](/es/validation/validation-and-errors): colecciones, fallos parciales, códigos, mensajes y revalidación de instancias.
6. [Validación en controladores y respuestas](/es/validation/controllers-and-http): ejemplos ejecutables API y WEB con sus respuestas.

## Elegir el punto de entrada

| Contexto | Frontera de validación |
| --- | --- |
| Controlador HTTP o función de ruta | El parámetro schema recibe el cuerpo decodificado mediante el contenedor. Query string y cabeceras son otras entradas de la petición. |
| Tool MCP | Su declaración tipada controla argumentos y salida estructurada; el adaptador también trata schemas anidados en contenedores compatibles. |
| Método remoto Realtime | El enlace de argumentos valida los parámetros declarados frente a la invocación. |
| WebSocket directo, servicio, archivo importado, job o entrada de consola | Decodifica la fuente real y llama explícitamente a `await Validator.validate(datos, TuSchema)`. Una anotación Python no identifica por sí sola esa fuente. |

El adaptador decide códigos de estado, redirecciones o errores del protocolo. `Validator.validate()` devuelve un registro o lanza una excepción; nunca devuelve una respuesta HTTP. Revisa los [ejemplos de integración](/es/validation/integrations) antes de trasladar el comportamiento de un transporte a otro.

Este módulo no tiene un `config/schemas.py` global ni un interruptor de entorno `SCHEMA_*`. Declara la política en los campos y reglas. Las comprobaciones SQL, de red o archivos utilizan los servicios y recursos indicados expresamente en sus ejemplos. Mantén separados validación, autorización, restricciones duraderas de base de datos y persistencia.

Si una acción recibe datos sin procesar, valídalos antes de usar el pedido.

```python
from orionis.schemas.validator import Schema as Validator

payload = await request.data()
order = await Validator.validate(payload, OrderInput)
print(order.toDict().keys())
```

## Ejecutar la primera validación

**Comprobación CLI opcional.** El módulo es autocontenido para comparar casos válidos e inválidos; no sustituye ni condiciona el controlador anterior.

Crea el directorio `tools` si hace falta y guarda **todo** este código en `app/console/commands/docs_try_validation_command.py`:

```python
"""Validate synthetic order data without an HTTP server or database."""

import json
from orionis.schemas import Schema
from orionis.schemas.constraints import GreaterThan, MaxLength, MinLength
from orionis.schemas.exceptions import ValidationException
from orionis.schemas.fields import Field
from orionis.schemas.metadata import Coerce
from orionis.schemas.rules import Email
from orionis.schemas.validator import Schema as Validator
from orionis.console.base import BaseCommand


class OrderInput(Schema, forbid_unknown_fields=True):
    """Describe an order preview and reject undeclared fields.

    Attributes
    ----------
    product : str
        Product name containing between 2 and 80 characters.
    quantity : int
        Positive quantity accepting explicitly coercible input.
    email : str
        Syntactically valid email for this synthetic preview.
    gift_wrap : bool
        Optional wrapping preference, defaulting to false.
    """

    product: Field[
        str,
        MinLength(2, message="Product must contain at least 2 characters."),
        MaxLength(80),
    ]
    quantity: Field[int, Coerce(), GreaterThan(0, message="Quantity must be positive.")]
    email: Field[str, Email(message="Enter a valid email.")]
    gift_wrap: bool = False


async def main() -> None:
    """Validate one accepted payload and report three rejected fields.

    Returns
    -------
    None
        Print the typed preview and structured validation errors.
    """
    source = {"product": "Notebook", "quantity": "2", "email": "ada@example.com"}
    order = await Validator.validate(source, OrderInput)
    # Print only synthetic demonstration results through the CLI output stream.
    print("validated=" + json.dumps(order.toDict(), sort_keys=True))  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"quantity_type={type(order.quantity).__name__}")  # noqa: T201
    # Print only synthetic demonstration results through the CLI output stream.
    print(f"source_quantity={source['quantity']!r}")  # noqa: T201

    invalid = {"product": "x", "quantity": "0", "email": "invalid"}
    try:
        await Validator.validate(invalid, OrderInput)
    except ValidationException as error:
        # Print only synthetic demonstration results through the CLI output stream.
        print(json.dumps(error.error(), indent=2, sort_keys=True))  # noqa: T201
    else:
        message = "Invalid input was accepted."
        raise AssertionError(message)


class DocsTryValidationCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:try-validation"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        await main()
        return 0
```

Ejecútalo en el entorno del proyecto:

```shell
uv run orionis docs:try-validation
```

Salida esperada:

```text
validated={"email": "ada@example.com", "gift_wrap": false, "product": "Notebook", "quantity": 2}
quantity_type=int
source_quantity='2'
{
  "errors": {
    "email": [
      {
        "message": "Enter a valid email.",
        "rule": "email"
      }
    ],
    "product": [
      {
        "message": "Product must contain at least 2 characters.",
        "rule": "min_length"
      }
    ],
    "quantity": [
      {
        "message": "Quantity must be positive.",
        "rule": "gt"
      }
    ]
  },
  "message": "Product must contain at least 2 characters. (and 2 more errors)"
}
```

La entrada aceptada produce un `OrderInput`, convierte únicamente la cantidad marcada, aplica el valor omitido `gift_wrap=False` y conserva el diccionario original `source`. `forbid_unknown_fields=True` también rechaza campos no declarados; sin esa opción, los campos desconocidos normalmente se ignoran.

La entrada rechazada informa de tres fallos. `"0"` se convierte en el entero cero y después incumple la restricción positiva. `gift_wrap` no lleva `Coerce()`: una cadena `"false"` no sería aceptada como su valor booleano. `Email()` comprueba el formato de la dirección; no prueba su titularidad ni envía correo. El ejercicio termina normalmente después de capturar el fallo esperado; no crea un pedido.
