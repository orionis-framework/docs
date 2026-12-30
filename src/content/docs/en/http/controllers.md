---
title: "HTTP controllers"
description: "Generate controllers, implement resource or invokable actions, and receive route parameters, validated input and container dependencies."
editUrl: true
lastUpdated: false
---

An HTTP controller coordinates an endpoint's request, services and response. Orionis prepares dispatch metadata during HTTP startup, then constructs the controller through the container when a matching request reaches its action. Keep endpoint coordination in the controller and reusable business operations in services.

## Generating a controller

Add the action to the appropriate controller already used by your application. Only when a new controller module is needed is the generator below an optional helper; retain existing files and choose a free name.

```bash
uv run orionis make:http-controller user
uv run orionis make:http-controller --help
```

The command generates `app/http/controllers/user_controller.py`. Implement its actions before registering them as working endpoints. Generated actions contain docstrings and implicitly return `None` until implemented.

| Argument or option | Default | Effect |
| --- | --- | --- |
| `name` | Required | Select the generated file and class name. |
| `--invoke` | `False` | Generate one `__call__` action. |
| `--api` | `False` | Use `JSONResponse` in imports, return annotations and docstrings. |

Resource and Invokable describe the class structure. `--api` can accompany either structure. The compatibility launcher also delegates to this CLI through `uv run python reactor make:http-controller user`.

### Location and name normalization

The generator uses the `app_http_controllers` application path, initially `app/http/controllers`. Changing that application path changes its destination.

| `name` | Class | Project-relative file |
| --- | --- | --- |
| `ExampleController` | `ExampleController` | `app/http/controllers/examplecontroller.py` |
| `UserController` | `UserController` | `app/http/controllers/usercontroller.py` |
| `user_controller` or `user` | `UserController` | `app/http/controllers/user_controller.py` |
| `admin/user` | `UserController` | `app/http/controllers/admin/user_controller.py` |

Use snake_case input for snake_case filenames. PascalCase input is lowercased as a whole when deriving the filename. Subdirectories using `/` or `\` and a final `.py` extension are supported. The generator creates directories and rejects absolute paths, `..` segments and hyphenated names. Existing files are preserved and reported as already present.

<a id="generated-code"></a>

## Resource Controllers

The default generator supplies seven asynchronous methods, each initially accepting only `self` and returning the annotation `HttpResponse`.

| Action | Intended responsibility |
| --- | --- |
| `index` | List resources. |
| `create` | Show the creation form. |
| `store` | Store a resource. |
| `show` | Show one resource. |
| `edit` | Show its editing form. |
| `update` | Update a resource. |
| `destroy` | Remove a resource. |

`BaseController`, imported from `orionis.http.base`, is the framework's controller marker. Implement persistence, validation and authorization through the corresponding services and middleware. `HttpResponse` is the public alias of `Response`.

### Implementing actions and registering routes

Add these actions to a suitable application controller, or use this complete class in a new example module when the path is free. If `user_controller.py` already implements application behavior, retain it and choose a distinct class/module name, updating the matching route import.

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

Import the class into the file registered as API, usually `routes/api.py`.

```python
from app.http.controllers.user_controller import UserController
from orionis.support.facades import Route

Route.get("/users", [UserController, "index"]).name("users.index")
Route.get("/users/{user_id:int}", [UserController, "show"]).name("users.show")
```

`GET /users` returns `{"users": []}` and `GET /users/42` returns `{"id": 42}`. Register every implemented action explicitly with the appropriate HTTP method. The `[Class, "method"]` form also accepts a tuple. Pass the class and method name to the router so the container can construct and invoke it.

<a id="generated-code-1"></a>

## Invokable Controllers

Generate a controller devoted to a single operation.

```bash
uv run orionis make:http-controller user_summary --invoke --api
```

### Implementing and registering the single action

Implement `app/http/controllers/user_summary_controller.py`.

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

Register the class directly in `routes/api.py`.

```python
from app.http.controllers.user_summary_controller import UserSummaryController
from orionis.support.facades import Route

Route.get("/user-summary", UserSummaryController)
```

`GET /user-summary` invokes `__call__()` and returns `{"status": "ready"}` with HTTP `200`. A `[UserSummaryController, "__call__"]` pair is also accepted. Controller instances and bound methods are unsupported route actions.

## Controllers with --api

### Resource Controller for API

```bash
uv run orionis make:http-controller user --api
```

This generates the same seven resource methods with `JSONResponse` annotations, including `create` and `edit`. Use this as an alternative to the first generator command, with a fresh destination or your existing implementation.

### Invokable Controller for API

Combining `--invoke --api` generates a single `__call__` method annotated with `JSONResponse`, as used by the summary example. The flags select template structure and annotations. Implement the response and register its route separately.

### Annotations, responses and API context

The configured `app.withRouting(api=..., web=...)` argument establishes the route's context. Choose its session, authentication and CSRF behavior in [Routing](/en/http/routing#separating-api-and-web-routes).

Return an explicit `Response` for control of status, headers, cookies or content. A direct `dict` or `msgspec.Struct` result becomes a JSON response with HTTP `200`. A returned Orionis `Schema` is additionally validated against its own schema type. To return a validated schema with a different status or extra headers, [use `response.schema()`](/en/http/responses#validated-response). An invalid output schema raises `ResponseValidationException` as a server failure. Return annotations alone perform no result conversion or output validation. See [Responses](/en/http/responses).

## Comparing variants

Arguments in this table follow `uv run orionis make:http-controller`.

| Structure | Arguments | Generated actions | Annotation | Registration |
| --- | --- | --- | --- | --- |
| Resource | `user` | Seven resource methods. | `HttpResponse` | `[UserController, "index"]` |
| Invokable | `user --invoke` | `__call__` | `HttpResponse` | `UserController` |
| Resource with API | `user --api` | Seven resource methods. | `JSONResponse` | `[UserController, "index"]` |
| Invokable with API | `user --invoke --api` | `__call__` | `JSONResponse` | `UserController` |

## Parameters and dependency injection

The container resolves annotated constructor dependencies, constructs the controller and invokes its action with the converted path parameters. Services used only by one action can be declared as action parameters. Preparation during startup leaves ordinary constructors and actions unexecuted.

Save these two concrete services in `app/services/user_label_service.py`.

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

Save this controller in `app/http/controllers/show_user_controller.py`.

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

This is an alternative action for the example's `/users/{user_id:int}` route. Use one example registration for that method/path; integrate the injected action into the relevant existing controller instead of replacing an unrelated application endpoint.

```python
from app.http.controllers.show_user_controller import ShowUserController
from orionis.support.facades import Route

Route.get("/users/{user_id:int}", ShowUserController)
```

`GET /users/42` returns `{"id": 42, "label": "User 42", "path": "/users/42"}`.

- `labels` is resolved for the constructor. Concrete services with resolvable constructors can be built automatically. Interfaces and abstract services need a registered binding.
- `audit` is a server dependency resolved for the action.
- `request: Request` obtains the active request from its HTTP scope. Keep this annotation and other injectable types available at runtime.
- `user_id` is supplied to the action by its path parameter name. The `int` path converter controls conversion. Accept all declared path parameters or capture them with `**kwargs`.

Services follow their registered container lifetimes. Choose a scoped binding for request-local state and keep that state out of shared singleton objects. See [Bindings and invocation](/en/application/container/bindings-and-invocation) and [Scopes and concurrency](/en/application/container/scopes-and-concurrency).

### Validated input

A schema-annotated action parameter is resolved from `await request.data()` and validated before the action runs. Path parameters remain separately supplied keyword arguments. Keep schema imports available at runtime and use its declaration class as the annotation. Review [Requests and validation](/en/http/validation) for full examples, opt-in coercion and web/API error behavior.

For manual validation, give the action the request and return the validated public fields. Define ProfileInput in your schema module.

```python
from orionis.http import Request, response
from orionis.schemas.validator import Schema as Validator

async def preview(self, request: Request):
    data = await request.data()
    profile = await Validator.validate(data, ProfileInput)
    return response.schema(profile)
```

## Organization and considerations

Group controllers by domain under the configured controller path. Use asynchronous actions for I/O and await the underlying APIs. Synchronous actions run on the request's event loop, so use an appropriate worker or service for blocking operations.

The constructor and action execute within the current request scope. Store state needed beyond that scope in a persistent service and persist uploads before scheduling later work. Application and route middleware can return a response before the action runs. See [Middleware](/en/http/middleware), [Exceptions](/en/http/exceptions) and [Responses](/en/http/responses) for the surrounding processing.

In `bootstrap/app.py`, keep the existing route files in the same registration. Finish configuration before creating the application.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```
