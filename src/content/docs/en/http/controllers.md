---
title: "HTTP controllers"
description: "Generate Resource or Invokable controllers, use --api, register actions in routes and receive parameters and dependencies."
editUrl: true
lastUpdated: false
---

An HTTP controller organizes the logic of one or several endpoints. When the router finds a match and middleware allow execution to continue, Orionis constructs the controller through the container, invokes its action and processes the returned response.

Keeping actions in controllers lets route files concentrate on endpoint declarations while services handle business logic.

**Resource and Invokable are two controller structures. `--api` is an independent option that changes response annotations and can be used with either structure.**

## Generating a controller

From the project root, with its Python environment active, use the direct command:

```bash
orionis make:http-controller ExampleController
```

Or its alternative through the local `reactor` file:

```bash
python -B reactor make:http-controller ExampleController
```

The syntax is `make:http-controller name [--invoke] [--api]`:

| Argument or option | Required | Default | Effect |
| --- | --- | --- | --- |
| `name` | Yes | No value | Name used to construct the file and class. |
| `--invoke` | No | `False` | Generate only the `__call__` action instead of the seven Resource actions. |
| `--api` | No | `False` | Import `JSONResponse` and use it in return annotations and docstrings. |

`-h` or `--help` display help. The `--invoke` and `--api` options can be combined.

### Location and name normalization

The default destination is `app/http/controllers`, obtained from the `app_http_controllers` application path. Customizing that path changes the generator's destination.

| `name` | Generated class | Project-relative file |
| --- | --- | --- |
| `ExampleController` | `ExampleController` | `app/http/controllers/examplecontroller.py` |
| `UserController` | `UserController` | `app/http/controllers/usercontroller.py` |
| `user_controller` or `user` | `UserController` | `app/http/controllers/user_controller.py` |
| `admin/user` | `UserController` | `app/http/controllers/admin/user_controller.py` |

The filename is lowercase and gains `_controller` when the suffix is missing. The class is formed from underscore-separated segments and gains `Controller` when missing. **PascalCase words are not separated with underscores**: `UserController` produces `usercontroller.py`, not `user_controller.py`.

Subdirectories with `/` or `\` are supported, normalized to lowercase, as is a final extension such as `.py`. Directories are created automatically. Absolute paths, `..` segments and names containing hyphens are rejected.

The generator does not overwrite existing files and provides no `--force` option. The following variants are alternatives: use different names to keep several, or edit the file already generated.

Generated actions contain only a docstring. Add a response before registering an action as an endpoint. An empty action returns `None` and the HTTP kernel raises `TypeError`.

## Resource Controllers

A Resource Controller groups actions related to a resource. Use it when listing, forms, creation, updates and deletion belong to the same entity.

This is the default structure:

```bash
orionis make:http-controller UserController
```

Local alternative:

```bash
python -B reactor make:http-controller UserController
```

<a id="generated-code"></a>

The generated `UserController` inherits from `orionis.http.base.BaseController` and declares seven async methods. Each accepts `self` and has the return annotation `HttpResponse`, the public alias for `Response`.

| Action | Typical use |
| --- | --- |
| `index` / `show` | List resources or display one resource. |
| `create` / `store` | Display a creation form or save the submitted data. |
| `edit` / `update` | Display an editing form or update the resource. |
| `destroy` | Delete the resource. |

Register each action under the HTTP method and URL your application needs. Add identifiers, schemas or injected services to the corresponding method signature.

### Implementing actions and registering routes

To try two read actions, replace the example file with this minimal implementation:

```python
from orionis.http import HttpResponse, response
from orionis.http.base import BaseController


class UserController(BaseController):
    async def index(self) -> HttpResponse:
        return response.json({"users": []})

    async def show(self, user_id: int) -> HttpResponse:
        return response.json({"id": user_id})
```

In the file registered as API, usually `routes/api.py`:

```python
from app.http.controllers.usercontroller import UserController
from orionis.support.facades import Route

Route.get("/users", [UserController, "index"])
Route.get("/users/{user_id:int}", [UserController, "show"])
```

`GET /users` returns `{"users": []}`; `GET /users/42` returns `{"id": 42}`. The second action adds `user_id` to its signature to receive the route parameter.

The `[Class, "action"]` pair identifies the method without executing it. A tuple is also supported. Pass the class without instantiating it.

**There is no automatic Resource route registration.** The generator does not associate HTTP verbs with actions: this example chooses GET for both reads. Declare other routes explicitly with the HTTP methods appropriate for your implemented actions. See [Routing](/en/http/routing).

## Invokable Controllers

An Invokable Controller concentrates one operation in `__call__`. Use it for an endpoint with a specific responsibility, without grouping several actions in the class.

```bash
orionis make:http-controller UserController --invoke
```

Local alternative:

```bash
python -B reactor make:http-controller UserController --invoke
```

<a id="generated-code-1"></a>

With `--invoke`, the generated class declares `async def __call__(self) -> HttpResponse`. Add any route parameters or injected dependencies to this signature.

### Implementing and registering the single action

Replace the skeleton with an implementation that returns a response:

```python
from orionis.http import HttpResponse, response
from orionis.http.base import BaseController


class UserController(BaseController):
    async def __call__(self) -> HttpResponse:
        return response.text("User endpoint ready")
```

In the route file:

```python
from app.http.controllers.usercontroller import UserController
from orionis.support.facades import Route

Route.get("/user-summary", UserController)
```

`GET /user-summary` executes `__call__()` and returns the text with status `200`. `[UserController, "__call__"]` is also supported, although passing the class expresses the same intent more briefly. The router does not accept an instance or bound method as an action.

## Controllers with --api

<a id="resource-controller-for-api"></a>

`--api` replaces the `HttpResponse` import with `JSONResponse`, changes return annotations and the type mentioned in docstrings. It adds no response code, serialization, routes or persistence.

The structure still depends on `--invoke`: without that option, all seven Resource actions remain, including `create` and `edit`; with it, only `__call__` is generated.

<a id="invokable-controller-for-api"></a>

For example, generate an API controller for a single status endpoint:

```bash
orionis make:http-controller status --invoke --api
```

Implement the generated action in `app/http/controllers/status_controller.py`:

```python
from orionis.http import JSONResponse, response
from orionis.http.base import BaseController


class StatusController(BaseController):
    async def __call__(self) -> JSONResponse:
        return response.json({"status": "ready"})
```

Register it in `routes/api.py`:

```python
from app.http.controllers.status_controller import StatusController
from orionis.support.facades import Route

Route.get("/status", StatusController)
```

### Annotations, responses and API context

A `JSONResponse` annotation does not itself convert the returned value. The examples construct responses through `response.json(...)`.

Separately, the kernel accepts `dict` or `msgspec.Struct` results and converts them into `JSONResponse` with status `200`, independently of `--api` and the annotation. It does not convert arbitrary values: construct a text response with `response.text(...)`, for example. See [HTTP responses](/en/http/responses).

API or WEB context comes from `app.withRouting(...)` configuration, rather than `--api`, the controller name or its annotation. A controller generated without `--api` can also return JSON, as the first Resource example does. See [Separating API and WEB routes](/en/http/routing#separating-api-and-web-routes).

## Comparing variants

Arguments in the table follow `orionis make:http-controller` or `python -B reactor make:http-controller`. The type is the expected return once the action is implemented, rather than a response already created by the skeleton.

| Structure | Arguments | Generated actions | Return annotation | Typical use | Route registration |
| --- | --- | --- | --- | --- | --- |
| Resource | `UserController` | All seven resource actions. | `HttpResponse` | Several operations for one resource. | `[UserController, "index"]` |
| Invokable | `UserController --invoke` | `__call__` | `HttpResponse` | One specific operation. | `UserController` |
| Resource with API | `UserController --api` | The same seven actions. | `JSONResponse` | Several operations returning JSON. | `[UserController, "index"]` |
| Invokable with API | `UserController --invoke --api` | `__call__` | `JSONResponse` | One operation returning JSON. | `UserController` |

## Parameters and dependency injection

When handling a route, Orionis constructs the controller class and resolves its constructor's annotated dependencies. It then invokes the action, supplying route parameters by name and resolving its remaining dependencies. Preparing metadata during startup does not execute ordinary constructors or actions.

This example uses two concrete services without dependencies, which the container can construct automatically. Save `app/services/user_label_service.py`:

```python
import logging


class UserLabelService:
    def label(self, user_id: int) -> str:
        return f"User {user_id}"


class UserAuditService:
    def recordView(self, user_id: int, path: str) -> None:
        logging.getLogger(__name__).info("Viewing user %s at %s", user_id, path)
```

In `app/http/controllers/show_user_controller.py`:

```python
from app.services.user_label_service import UserAuditService, UserLabelService
from orionis.http import JSONResponse, Request, response
from orionis.http.base import BaseController


class ShowUserController(BaseController):
    def __init__(self, labels: UserLabelService) -> None:
        self.labels = labels

    async def __call__(
        self,
        request: Request,
        user_id: int,
        audit: UserAuditService,
    ) -> JSONResponse:
        audit.recordView(user_id, request.path)
        return response.json({
            "id": user_id,
            "label": self.labels.label(user_id),
            "path": request.path,
        })
```

Register the class in `routes/api.py`, replacing the equivalent declaration if already using that path:

```python
from app.http.controllers.show_user_controller import ShowUserController
from orionis.support.facades import Route

Route.get("/users/{user_id:int}", ShowUserController)
```

`GET /users/42` returns `{"id": 42, "label": "User 42", "path": "/users/42"}`.

- `labels: UserLabelService` lets the container construct and inject the service into the constructor. Abstract services or contracts need their corresponding binding.
- `audit: UserAuditService` resolves when invoking this action. The client does not send it in the URL or payload: it is a server dependency.
- `request: Request` obtains the current request registered in the HTTP scope; you do not construct it manually.
- `user_id` arrives as an integer through the `{user_id:int}` converter. Accept that name in the action, including when receiving `Request`.
- Annotations identify dependencies, while the converter declared in the route determines segment conversion. Adding `: int` only to the signature does not change the route pattern.
- `Response` is the action's return value; the controller does not automatically receive a pre-created response.

Use the constructor for services shared by several actions of a class and method parameters for services needed by one action. The same mechanism applies to Resource actions: if you rename `__call__` to `show`, register `[ShowUserController, "show"]`. Constructor dependencies resolve first, followed by action arguments; route values are supplied to the action, rather than the constructor.

This example needs no bindings because both services are concrete and auto-constructible. To share the same instance between resolutions, configure its [lifetime](/en/application/container/bindings-and-invocation). Injection happens when Orionis constructs and invokes the controller; a direct Python call such as `controller.show(...)` requires you to supply its arguments.

## Set a wire protocol for a static endpoint

A client that consumes a versioned feed may need the same response format for a successful read, a rejected request and a controller failure. A controller can declare an `IHttpEndpointPolicy` for that purpose. Use a dedicated static HTTP path: the kernel selects its policy by path before matching the method or running middleware. A parameterized path with a policy raises `TypeError` at boot. Keep request-specific state out of the policy because the kernel reuses one instance per policy class.

Save this controller and its policy in `app/http/controllers/feed_controller.py`. The feed requires a version header and includes the supported version on every response.

```python
from typing import ClassVar

from orionis.http import Request, Response, response
from orionis.http.adapters.request.contracts.transport import TransportAdapter
from orionis.http.contracts.endpoint_policy import IHttpEndpointPolicy


class FeedPolicy(IHttpEndpointPolicy):
    def before(self, adapter: TransportAdapter) -> Response | None:
        if adapter.headers().get("x-feed-version") == "1":
            return None
        return response.json({"error": "version_required"}, status_code=400)

    async def response(self, response: Response) -> Response:
        return response.withHeaders({"X-Feed-Version": "1"})

    async def exception(
        self, exception: Exception, request: Request | TransportAdapter
    ) -> Response:
        return response.json({"error": "feed_failed"}, status_code=500)


class FeedController:
    http_protocol_policy: ClassVar[type[FeedPolicy]] = FeedPolicy

    async def __call__(self) -> Response:
        return response.json({"revision": 1})
```

Register the controller in `routes/api.py`:

```python
from app.http.controllers.feed_controller import FeedController
from orionis.support.facades import Route

Route.get("/feed", FeedController)
```

With the development server running and the default API prefix empty, send `GET /feed` with `X-Feed-Version: 1`. Expect HTTP 200 and `{"revision":1}`. Omit the header to receive HTTP 400 and `{"error":"version_required"}`. Both responses include `X-Feed-Version: 1`.

- `before(adapter)` runs synchronously, before admission and middleware. Return `None` to continue or a response to finish early. The adapter provides connection metadata at this stage.
- `async response(response)` adapts outgoing responses, including early rejections. Preserve headers and status when adding protocol metadata.
- `async exception(exception, request)` supplies the protocol response for execution failures after Orionis reports them. Here every such failure returns a fixed 500 envelope. A protocol that distinguishes authorization, validation or other failures must map those exceptions to its own statuses. The optional `isExpectedFailure(exception)` hook returns `False` by default and can classify expected protocol rejections for reporting. [HTTP exception handling](/en/http/exceptions)

A policy can set the class attribute `monitor_disconnects = True` to enable proactive cancellation for its static path when the client disconnects. The default is `False`. The application reads the paths from the compiled policies at startup. [HTTP disconnection handling](/en/http/middleware)

The `TransportAdapter` passed to `before` exposes synchronous methods on ASGI and RSGI. Read the remote address with `client()`, the URL scheme with `scheme()`, and the method and path with `method()` and `path()`. These four can return `None`. Use `headers()` to read request headers and `wantsJson()` to check the Accept header. `setClient(ip)`, `setScheme(value)` and `setState(key, value)` record overrides on the adapter. `getScope()` returns a dictionary with those overrides applied and preserves the original server scope.

## Organization and considerations

Group controllers within `app/http/controllers` by responsibility or domain as the project grows; for example, `admin/user` generates a class inside `admin`. Use consistent names, Resource for a resource's actions and Invokable for specific operations. These are organizational recommendations, rather than router restrictions.

Keep HTTP coordination in controllers and delegate business logic to services. The base class does not perform database operations or automatically implement generated actions.

[Middleware](/en/http/middleware) execute before invocation and may prevent it. If an action fails, HTTP layers and the kernel delegate handling to the [exception system](/en/http/exceptions). For formats, headers, cookies or downloads, see [Responses](/en/http/responses).
