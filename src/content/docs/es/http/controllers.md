---
title: "Controladores HTTP"
description: "Genera controladores, implementa acciones Resource o Invokable y recibe parámetros de ruta, entradas validadas y dependencias del contenedor."
editUrl: true
lastUpdated: false
---

Un controlador HTTP coordina la petición, los servicios y la respuesta de un endpoint. Orionis prepara los metadatos de invocación durante el arranque HTTP y construye el controlador mediante el contenedor cuando una petición coincidente llega a su acción. Mantén la coordinación HTTP en el controlador y las operaciones de negocio reutilizables en servicios.

## Generar un controlador

Añade la acción al controlador adecuado que tu aplicación ya utiliza. Solo si necesitas un módulo nuevo, el generador siguiente es una ayuda opcional; conserva los archivos existentes y elige un nombre libre.

```bash
uv run orionis make:http-controller user
uv run orionis make:http-controller --help
```

El comando genera `app/http/controllers/user_controller.py`. Implementa sus acciones antes de registrarlas como endpoints funcionales. Las acciones generadas contienen docstrings y devuelven implícitamente `None` hasta que se implementan.

| Argumento u opción | Valor inicial | Efecto |
| --- | --- | --- |
| `name` | Obligatorio | Elegir el nombre del archivo y la clase generados. |
| `--invoke` | `False` | Generar una acción `__call__`. |
| `--api` | `False` | Utilizar `JSONResponse` en imports, anotaciones de retorno y docstrings. |

Resource e Invokable describen la estructura de la clase. `--api` puede acompañar cualquiera de ellas. El lanzador de compatibilidad también delega en este CLI mediante `uv run python reactor make:http-controller user`.

<a id="ubicación-y-normalización-de-nombres"></a>

### Ubicación y normalización del nombre

El generador utiliza la ruta de aplicación `app_http_controllers`, inicialmente `app/http/controllers`. Personalizar esa ruta cambia su destino.

| `name` | Clase | Archivo relativo al proyecto |
| --- | --- | --- |
| `ExampleController` | `ExampleController` | `app/http/controllers/examplecontroller.py` |
| `UserController` | `UserController` | `app/http/controllers/usercontroller.py` |
| `user_controller` o `user` | `UserController` | `app/http/controllers/user_controller.py` |
| `admin/user` | `UserController` | `app/http/controllers/admin/user_controller.py` |

Utiliza entradas snake_case para obtener archivos snake_case. Una entrada PascalCase se convierte en minúsculas como una sola palabra al derivar el archivo. Se admiten subdirectorios con `/` o `\` y una extensión final `.py`. El generador crea directorios y rechaza rutas absolutas, segmentos `..` y nombres con guiones. Los archivos existentes se conservan y se informa que ya existen.

<a id="resource-controllers"></a>
<a id="código-generado"></a>

## Controladores Resource

El generador predeterminado crea siete métodos asíncronos que inicialmente reciben sólo `self` y tienen la anotación de retorno `HttpResponse`.

| Acción | Responsabilidad prevista |
| --- | --- |
| `index` | Listar recursos. |
| `create` | Mostrar el formulario de creación. |
| `store` | Almacenar un recurso. |
| `show` | Mostrar un recurso. |
| `edit` | Mostrar su formulario de edición. |
| `update` | Actualizar un recurso. |
| `destroy` | Eliminar un recurso. |

`BaseController`, importado desde `orionis.http.base`, es la clase marcadora de controladores del framework. Implementa persistencia, validación y autorización mediante los servicios y middleware correspondientes. `HttpResponse` es el alias público de `Response`.

<a id="implementar-acciones-y-registrarlas-en-rutas"></a>

### Implementar acciones y registrar rutas

Añade estas acciones a un controlador adecuado de la aplicación o utiliza la clase completa en un módulo de ejemplo nuevo si la ruta está libre. Si `user_controller.py` ya implementa comportamiento propio, consérvalo y elige otro nombre de clase/módulo, ajustando el import de su ruta.

```python
from orionis.http import HttpResponse, response
from orionis.http.base import BaseController


class UserController(BaseController):
    """Handle user read endpoints."""

    async def index(self) -> HttpResponse:
        """Return the user listing.

        Returns
        -------
        HttpResponse
            JSON response containing the example collection.
        """
        return response.json({"users": []})

    async def show(self, user_id: int) -> HttpResponse:
        """Return the requested user identifier.

        Parameters
        ----------
        user_id : int
            Identifier converted from the route path.

        Returns
        -------
        HttpResponse
            JSON response containing the identifier.
        """
        return response.json({"id": user_id})
```

Importa la clase en el archivo registrado como API, habitualmente `routes/api.py`.

```python
from app.http.controllers.user_controller import UserController
from orionis.support.facades import Route

Route.get("/users", [UserController, "index"]).name("users.index")
Route.get("/users/{user_id:int}", [UserController, "show"]).name("users.show")
```

`GET /users` devuelve `{"users": []}` y `GET /users/42` devuelve `{"id": 42}`. Registra expresamente cada acción implementada con el método HTTP apropiado. La forma `[Clase, "método"]` admite también una tupla. Pasa la clase y el nombre del método al router para que el contenedor pueda construirla e invocarla.

<a id="invokable-controllers"></a>
<a id="código-generado-1"></a>

## Controladores Invokable

Genera un controlador dedicado a una operación.

```bash
uv run orionis make:http-controller user_summary --invoke --api
```

### Implementar y registrar la acción única

Implementa `app/http/controllers/user_summary_controller.py`.

```python
from orionis.http import JSONResponse, response
from orionis.http.base import BaseController


class UserSummaryController(BaseController):
    """Handle the user summary endpoint."""

    async def __call__(self) -> JSONResponse:
        """Return the endpoint status.

        Returns
        -------
        JSONResponse
            JSON response declaring that the endpoint is ready.
        """
        return response.json({"status": "ready"})
```

Registra directamente la clase en `routes/api.py`.

```python
from app.http.controllers.user_summary_controller import UserSummaryController
from orionis.support.facades import Route

Route.get("/user-summary", UserSummaryController)
```

`GET /user-summary` invoca `__call__()` y devuelve `{"status": "ready"}` con HTTP `200`. También se acepta el par `[UserSummaryController, "__call__"]`. El router rechaza instancias de controlador y métodos ligados como acciones de ruta.

## Controladores con --api

<a id="resource-controller-para-api"></a>

### Controlador Resource para API

```bash
uv run orionis make:http-controller user --api
```

Genera los mismos siete métodos Resource con anotaciones `JSONResponse`, incluidos `create` y `edit`. Utiliza esta variante como alternativa al primer comando, con un destino nuevo o tu implementación existente.

<a id="invokable-controller-para-api"></a>

### Controlador Invokable para API

La combinación `--invoke --api` genera un solo método `__call__` anotado con `JSONResponse`, como utiliza el ejemplo de resumen. Las opciones seleccionan la estructura y las anotaciones de la plantilla. Implementa la respuesta y registra su ruta por separado.

### Anotaciones, respuestas y contexto API

El argumento configurado en `app.withRouting(api=..., web=...)` establece el contexto de la ruta. Elige su comportamiento de sesión, autenticación y CSRF en [Rutas](/es/http/routing#separar-rutas-api-y-web).

Devuelve una `Response` explícita para controlar estado, encabezados, cookies o contenido. Un resultado directo `dict` o `msgspec.Struct` se convierte en una respuesta JSON con HTTP `200`. Un `Schema` de Orionis devuelto directamente se valida además contra su propio tipo de esquema. Para devolver un schema validado con otro estado o con cabeceras adicionales, [usa `response.schema()`](/es/http/responses#validated-response). Una salida inválida produce `ResponseValidationException` como fallo del servidor. Las anotaciones de retorno por sí solas no convierten ni validan la salida. Consulta [Respuestas](/es/http/responses).

## Comparación de modalidades

Los argumentos de esta tabla siguen a `uv run orionis make:http-controller`.

| Estructura | Argumentos | Acciones generadas | Anotación | Registro |
| --- | --- | --- | --- | --- |
| Resource | `user` | Siete métodos Resource. | `HttpResponse` | `[UserController, "index"]` |
| Invokable | `user --invoke` | `__call__` | `HttpResponse` | `UserController` |
| Resource con API | `user --api` | Siete métodos Resource. | `JSONResponse` | `[UserController, "index"]` |
| Invokable con API | `user --invoke --api` | `__call__` | `JSONResponse` | `UserController` |

## Parámetros e inyección de dependencias

El contenedor resuelve las dependencias anotadas del constructor, construye el controlador e invoca su acción con los parámetros de ruta convertidos. Los servicios utilizados sólo por una acción pueden declararse como parámetros de esa acción. La preparación durante el arranque deja sin ejecutar los constructores y las acciones ordinarias.

Guarda estos dos servicios concretos en `app/services/user_label_service.py`.

```python
import logging


class UserLabelService:
    """Build display labels for users."""

    def label(self, user_id: int) -> str:
        """Build the example user's label.

        Parameters
        ----------
        user_id : int
            User identifier included in the label.

        Returns
        -------
        str
            Display label for the requested identifier.
        """
        return f"User {user_id}"


class UserAuditService:
    """Record visits to user endpoints."""

    def recordView(self, user_id: int, path: str) -> None:
        """Record the requested identifier and path.

        Parameters
        ----------
        user_id : int
            Identifier of the requested user.
        path : str
            Path of the current HTTP request.

        Returns
        -------
        None
            Write the visit to the module logger.
        """
        logging.getLogger(__name__).info("Viewing user %s at %s", user_id, path)
```

Guarda este controlador en `app/http/controllers/show_user_controller.py`.

```python
from app.services.user_label_service import UserAuditService, UserLabelService
from orionis.http import JSONResponse, Request, response
from orionis.http.base import BaseController


class ShowUserController(BaseController):
    """Coordinate the user endpoint and its services."""

    def __init__(self, labels: UserLabelService) -> None:
        """Store the user label service.

        Parameters
        ----------
        labels : UserLabelService
            Service resolved by the container.

        Returns
        -------
        None
            Retain the service for this controller instance.
        """
        self.labels = labels

    async def __call__(
        self,
        request: Request,
        user_id: int,
        audit: UserAuditService,
    ) -> JSONResponse:
        """Return the user label and record the visit.

        Parameters
        ----------
        request : Request
            Current request resolved from its HTTP scope.
        user_id : int
            Identifier converted from the route path.
        audit : UserAuditService
            Service resolved for the action invocation.

        Returns
        -------
        JSONResponse
            User identifier, label and request path.
        """
        audit.recordView(user_id, request.path)
        return response.json({
            "id": user_id,
            "label": self.labels.label(user_id),
            "path": request.path,
        })
```

Esta es una acción alternativa para la ruta de ejemplo `/users/{user_id:int}`. Utiliza un solo registro de ejemplo para ese método/path; integra la acción con inyección en el controlador correspondiente sin reemplazar un endpoint ajeno de la aplicación.

```python
from app.http.controllers.show_user_controller import ShowUserController
from orionis.support.facades import Route

Route.get("/users/{user_id:int}", ShowUserController)
```

`GET /users/42` devuelve `{"id": 42, "label": "User 42", "path": "/users/42"}`.

- `labels` se resuelve para el constructor. Los servicios concretos con constructores resolubles se construyen automáticamente. Las interfaces y los servicios abstractos requieren un binding registrado.
- `audit` es una dependencia del servidor que se resuelve para la acción.
- `request: Request` obtiene la petición activa de su scope HTTP. Conserva esta anotación y los demás tipos inyectables disponibles en ejecución.
- `user_id` se proporciona a la acción por el nombre del parámetro de ruta. El convertidor `int` del path controla su conversión. Acepta todos los parámetros declarados o recíbelos con `**kwargs`.

Los servicios siguen sus ciclos de vida registrados en el contenedor. Elige un binding scoped para el estado local de la petición y mantén ese estado fuera de singletons compartidos. Consulta [Bindings e invocación](/es/application/container/bindings-and-invocation) y [Scopes y concurrencia](/es/application/container/scopes-and-concurrency).

### Entrada validada

Un parámetro de acción anotado con un esquema se resuelve a partir de `await request.data()` y se valida antes de ejecutar la acción. Los parámetros de ruta siguen suministrándose separadamente como argumentos nombrados. Conserva los imports del esquema disponibles en ejecución y utiliza su clase de declaración como anotación. Consulta [Peticiones y validación](/es/http/validation) para ejemplos completos, coerción explícita y errores web/API.

Para validar manualmente, recibe la petición en la acción y devuelve los campos públicos validados. Define ProfileInput en el módulo de esquemas.

```python
from orionis.http import Request, response
from orionis.schemas.validator import Schema as Validator

async def preview(self, request: Request):
    data = await request.data()
    profile = await Validator.validate(data, ProfileInput)
    return response.schema(profile)
```

## Organización y consideraciones

Agrupa los controladores por dominio dentro de la ruta configurada. Utiliza acciones asíncronas para I/O y espera sus APIs con `await`. Las acciones síncronas se ejecutan en el event loop de la petición, por lo que las operaciones bloqueantes requieren un worker o servicio apropiado.

El constructor y la acción se ejecutan dentro del scope de la petición actual. Guarda el estado que deba sobrevivir a ese scope en un servicio persistente y conserva los uploads antes de programar trabajo posterior. Los middleware de aplicación y ruta pueden responder antes de ejecutar la acción. Consulta [Middleware](/es/http/middleware), [Excepciones](/es/http/exceptions) y [Respuestas](/es/http/responses) para el procesamiento que los rodea.

En `bootstrap/app.py`, conserva los archivos de rutas existentes en el mismo registro. Completa la configuración antes de crear la aplicación.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```
