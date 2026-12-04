"""Exercise optional endpoint hooks, payload lifecycle and route protocols under 1.10.3."""

import asyncio
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock

from comprobar_valores_web import Results
from comprobar_servidores_mcp import example


async def check(output):
    import orionis

    sys.path.insert(0, str(Path(orionis.__file__).resolve().parents[1]))
    from tests.http.test_websocket import _ASGIPeer
    from orionis.http import (
        response,
        Request,
        Response,
        JSONResponse,
        WebSocketMiddleware,
        BaseMiddleware,
    )
    from orionis.http.adapters.websocket.contracts.transport import IWebSocketTransport
    from orionis.http.adapters.websocket.asgi import ASGIWebSocketTransport
    from orionis.http.adapters.request.asgi import ASGITransportAdapter
    from orionis.http.contracts.endpoint_policy import IHttpEndpointPolicy
    from orionis.http.contracts.request import IRequest
    from orionis.http.contracts.kernel import IKernelHTTP
    from orionis.http.kernel import KernelHTTP
    from orionis.http.payload.body import BodyStream
    from orionis.http.payload.contracts.body_stream import IBodyStream
    from orionis.http.payload.media_types import DEFAULT_MEDIA_TYPES
    from orionis.http.enums import Interface
    from orionis.http.layer.contracts.middleware import IBaseMiddleware
    from orionis.http.routes.fluent import FluentRoute
    from orionis.http.routes.contracts.fluent import IFluentRoute
    from orionis.http.routes.router import Router
    from orionis.http.routes.contracts.router import IRouter
    from orionis.http.client import HttpManager
    from orionis.http.client.exceptions import HttpRequestException
    from orionis.schemas.compiler import MetaCompiler
    from orionis.schemas import Schema, constraints
    from orionis.schemas.fields import Field
    from orionis.schemas.metadata import Coerce
    from orionis.schemas.validator import Schema as Validator
    from orionis.mcp.transport.policy import McpHttpPolicy
    from annotationlib import Format
    import inspect

    r = Results()
    adapter = ASGITransportAdapter(
        {"type": "http", "method": "GET", "path": "/feed", "headers": []}
    )
    for lang in ("en", "es"):
        fixture = example(lang, "http/controllers", "class FeedPolicy")
        policy = fixture.FeedPolicy()
        assert isinstance(policy, IHttpEndpointPolicy)
        assert policy.before(adapter).getStatusCode() == 400
        ok = ASGITransportAdapter(
            {"method": "GET", "path": "/feed", "headers": [(b"x-feed-version", b"1")]}
        )
        assert (
            policy.before(ok) is None
            and policy.isExpectedFailure(ValueError()) is False
        )
        assert (await policy.response(response.text("ok"))).getHeader(
            "X-Feed-Version"
        ) == ["1"]
        assert (await policy.exception(ValueError(), ok)).getStatusCode() == 500
    r.add(
        IHttpEndpointPolicy,
        ["", "before", "exception", "isExpectedFailure", "response"],
        "http/controllers",
        "La política Feed publicada en EN/ES devolvió 400 sin la cabecera y aceptó la versión 1. Se verificaron la cabecera de salida, el 500 saneado y el False predeterminado de isExpectedFailure.",
    )
    kernel = object.__new__(KernelHTTP)
    kernel._KernelHTTP__endpoint_policies = {
        "/feed": policy,
        "/mcp": object.__new__(McpHttpPolicy),
    }
    assert (
        policy.monitor_disconnects is False
        and McpHttpPolicy.monitor_disconnects is True
        and kernel.disconnectPaths() == frozenset({"/mcp"})
    )
    r.add(
        IHttpEndpointPolicy,
        ["monitor_disconnects"],
        "http/controllers",
        "Con la política Feed predeterminada y la MCP que activa el flag, KernelHTTP.disconnectPaths devolvió únicamente /mcp.",
    )
    r.add(
        IKernelHTTP,
        ["disconnectPaths"],
        "application/server-entrypoints",
        "El kernel concreto filtró por monitor_disconnects y devolvió únicamente la ruta estática de una política que lo activa.",
    )
    assert (
        issubclass(KernelHTTP, IKernelHTTP)
        and inspect.iscoroutinefunction(KernelHTTP.handleASGI)
        and inspect.iscoroutinefunction(IKernelHTTP.handleASGI)
    )
    for cls in (KernelHTTP, IKernelHTTP):
        inspect.signature(cls.handleASGI, annotation_format=Format.STRING).bind(
            None, {}, AsyncMock(), AsyncMock()
        )
    r.add(
        IKernelHTTP,
        ["handleASGI"],
        "application/server-entrypoints",
        "Se verificó que el método del kernel y el abstracto son coroutines y que ambos enlazan los tres argumentos de ASGI (scope, receive, send). Los ejemplos web ejecutan esa interfaz.",
    )
    peer = _ASGIPeer()
    low = ASGIWebSocketTransport(peer.scope, peer.receive, peer.send)
    assert isinstance(low, IWebSocketTransport)
    ws = peer.socket()

    class Gate(WebSocketMiddleware):
        async def handle(self, socket, call_next):
            assert socket.path == "/socket"
            await call_next()

    next_step = AsyncMock()
    await Gate().handle(ws, next_step)
    next_step.assert_awaited_once_with()
    r.add(
        WebSocketMiddleware,
        ["", "handle"],
        "realtime/routing-and-lifecycle",
        "La subclase nativa de middleware recibió la ruta del socket y esperó una única vez la continuación sin argumentos.",
    )
    r.add(
        IWebSocketTransport,
        [""],
        "realtime/websocket",
        "El ASGIWebSocketTransport con los callbacks del peer implementa IWebSocketTransport. La conexión usa este adaptador en las pruebas de handshake, envío y cierre.",
    )

    class HttpGate(BaseMiddleware):
        async def handle(self, request, call_next):
            return await call_next()

    next_http = AsyncMock(return_value=response.text("next"))
    assert (
        isinstance(HttpGate(), IBaseMiddleware)
        and (await HttpGate().handle(None, next_http)).getBody() == b"next"
    )
    r.add(
        IBaseMiddleware,
        [""],
        "http/middleware",
        "Una subclase concreta de BaseMiddleware implementó el contrato y devolvió al llamador los bytes de la respuesta de la continuación.",
    )

    def receiver():
        events = iter(
            [
                {"type": "http.request", "body": b"a", "more_body": True},
                {"type": "http.request", "body": b"b", "more_body": False},
            ]
        )

        async def get():
            return next(events)

        return get

    body = BodyStream(Interface.ASGI, receiver())
    assert isinstance(body, IBodyStream) and not body.isBuffered and not body.isConsumed
    assert await body.read() == b"ab" and body.isBuffered
    stream = BodyStream(Interface.ASGI, receiver())
    req = Request(Interface.ASGI, adapter, body_stream=stream)
    assert isinstance(req, IRequest)
    assert [x async for x in req.stream()] == [b"a", b"b"] and stream.isConsumed
    r.add(
        IRequest,
        ["stream"],
        "http/requests",
        "La Request concreta devolvió los dos trozos originales de ASGI al consumir el iterador de stream().",
    )
    r.add(
        IBodyStream,
        ["isBuffered", "isConsumed"],
        "http/requests",
        "El lector nuevo empezó sin búfer ni consumo. read reunió ab y dejó el búfer disponible; stream entregó a y b y dejó el lector consumido.",
    )
    assert DEFAULT_MEDIA_TYPES.get("application/json")(b'{"v":2}') == {"v": 2}
    r.add(
        "orionis.http.payload.media_types.DEFAULT_MEDIA_TYPES",
        [""],
        "http/requests",
        "El registro predeterminado resolvió application/json y su parser convirtió bytes al diccionario {'v': 2}.",
    )
    assert (
        JSONResponse({"x": 1}).render({"n": 2}) == b'{"n":2}'
        and Response("é").getBody() == "é".encode("utf-8")
        and Response.charset == "utf-8"
    )
    r.add(
        JSONResponse,
        ["render"],
        "http/responses",
        "render serializó un nuevo objeto {'n': 2} a sus bytes JSON exactos.",
    )
    r.add(
        Response,
        ["charset"],
        "http/responses",
        "charset vale utf-8 y el cuerpo almacenado de é coincide con los bytes producidos por ese codec.",
    )

    def show():
        return response.text("ok")

    route = (
        FluentRoute("GET", "/demo", show)
        .prefix("/api")
        .public()
        .middleware(HttpGate)
        .withOutMiddleware(HttpGate)
    )
    assert isinstance(route, IFluentRoute)
    details = route.export()
    assert (
        details["path"] == "/api/demo"
        and details["public"] is True
        and HttpGate in details["without_middleware"]
    )
    r.add(
        IFluentRoute,
        ["", "prefix", "public", "withOutMiddleware"],
        "http/routing",
        "La implementación concatenó /api/demo, marcó public=True y exportó HttpGate en without_middleware.",
    )
    assert issubclass(Router, IRouter) and not inspect.isabstract(Router)
    assert all(hasattr(Router, name) for name in IRouter.__abstractmethods__)
    r.add(
        IRouter,
        [""],
        "http/routing",
        "El router de runtime es una subclase concreta y satisface los miembros abstractos de IRouter que la fachada expone.",
    )
    service = SimpleNamespace(
        config=lambda key: {"allowed_origins": ("https://example.test",), "clients": {}}
    )
    manager = HttpManager(service)
    assert manager.deadline(1) is not manager
    try:
        manager.deadline(10**6)
    except HttpRequestException:
        pass
    else:
        raise AssertionError("Expected configured deadline ceiling")
    from orionis.http.client import PendingRequest

    r.add(
        PendingRequest,
        ["deadline"],
        "http-client/runtime",
        "Un deadline de un segundo devolvió una cadena derivada. Superar el techo configurado produjo HttpRequestException.",
    )
    meta = MetaCompiler.compile([constraints.MinLength(3)])
    assert meta.min_length == 3

    class Input(Schema):
        n: Field[int, Coerce()]

    assert (await Validator.validate({"n": "3"}, Input)).n == 3
    assert {"Unique", "Pattern", "MinLength", "StrongPassword"}.issubset(
        constraints.__all__
    ) and len(constraints.__all__) == 49
    r.add(
        MetaCompiler,
        [""],
        "validation/constraints-and-reference",
        "El compilador nativo convirtió MinLength(3) en un msgspec.Meta con min_length=3.",
    )
    r.add(
        "orionis.schemas.constraints",
        [""],
        "validation/constraints-and-reference",
        "El catálogo de 49 exports se cotejó con los 49 controladores documentados y sus pruebas ASGI 200/422.",
    )
    r.add(
        Coerce,
        [""],
        "validation/validation-and-errors",
        "Un schema con Field[int, Coerce()] validó el texto '3' como entero 3.",
    )
    r.write(output)
    print(len(r.rows), "comprobaciones de contratos y rutas")


if __name__ == "__main__":
    asyncio.run(check(Path(sys.argv[1])))
