"""Exercise the HTTP builder, ASGI peer and native catalog definitions without remote I/O."""

import argparse
import asyncio
from base64 import b64encode
import json
from pathlib import Path
import sys

from comprobar_valores_web import Results


async def requests(r):
    from orionis.http.client import HttpManager, PendingRequest
    from orionis.http.client.contracts import IHttpManager
    from orionis.http.client.contracts.transport import TransportResponse
    from orionis.http.client.request import PreparedRequest
    from orionis.http.client.testing.fake import FakeContext

    class Settings:
        def config(self, key):
            assert key == "http_client"
            return {
                "allowed_origins": ("https://example.test",),
                "clients": {"catalog": {"base_url": "https://example.test"}},
            }

    manager = HttpManager(Settings())
    base = manager.client("catalog")
    assert isinstance(manager, IHttpManager) and isinstance(base, PendingRequest)
    body = manager.response({"v": 1}, status=202, headers=(("X-A", "1"), ("X-A", "2")))
    assert body.status == 202 and json.loads(body.body) == {"v": 1}
    r.add(
        HttpManager,
        ["", "response"],
        "http-client/testing",
        "Un gestor configurado con un perfil autorizado construyó una respuesta fake 202 cuyo cuerpo JSON contiene v=1.",
    )
    r.add(
        IHttpManager,
        ["response"],
        "http-client/testing",
        "El gestor nativo, instancia de IHttpManager, construyó una respuesta fake 202 con JSON v=1.",
    )
    url = "https://example.test/route"
    verbs = "get query head options post put patch delete".split()
    fixtures = {
        (verb.upper(), url): manager.response(
            b"" if verb == "head" else b"ok", status=200
        )
        for verb in verbs
    }
    async with manager.fake(fixtures) as history:
        for verb in verbs:
            options = {"json": {"term": "demo"}} if verb == "query" else {}
            response = await getattr(base, verb)("/route", **options)
            assert response.status() == 200
            history.assertSent(lambda q: q.method == verb.upper() and q.url == url)
            r.add(
                PendingRequest,
                [verb],
                "http-client/requests",
                f"El terminal {verb} envió {verb.upper()} a /route en el perfil catalog. El receptor fake verificó verbo y URL.",
            )
        history.assertSentCount(8)
        assert (await base.send("GET", "/route")).status() == 200
        history.assertSentCount(9)
        r.add(
            PendingRequest,
            ["", "send"],
            "http-client/requests",
            "send('GET', '/route') retornó 200 y añadió un noveno intento a los ocho terminales comprobados.",
        )
    auth = b64encode(b"ada:demo").decode()
    chain = (
        base.baseUrl("https://example.test")
        .acceptJson()
        .withHeaders({"X-Demo": "A"})
        .withBasicAuth("ada", "demo")
        .timeout(2)
        .connectTimeout(1)
        .deadline(3)
    )
    async with manager.fake({("GET", url): body, ("POST", url): body}) as history:
        await chain.get("/route")

        def matches(q):
            headers = {k.lower(): v for k, v in q.headers}
            return (
                headers.get("accept") == "application/json"
                and headers.get("x-demo") == "A"
                and headers.get("authorization") == f"Basic {auth}"
                and q.url == url
                and q.timeouts == (1.0, 2.0, 2.0, 2.0)
            )

        history.assertSent(matches)
        await base.asForm().withToken("sample").post("/route", data={"n": "3"})
        history.assertSent(
            lambda q: (
                q.body == b"n=3"
                and ("authorization", "Bearer sample")
                in tuple((k.lower(), v) for k, v in q.headers)
            )
        )
    for name in [
        "baseUrl",
        "acceptJson",
        "withHeaders",
        "withBasicAuth",
        "connectTimeout",
        "timeout",
    ]:
        r.add(
            PendingRequest,
            [name],
            "http-client/requests",
            "El historial fake de la cadena comprobó origen, Accept JSON, X-Demo, autenticación básica de prueba y timeout de conexión de un segundo.",
        )
    for name in ["asForm", "withToken"]:
        r.add(
            PendingRequest,
            [name],
            "http-client/request-data",
            "La cadena envió n=3 como bytes de formulario y la cabecera Bearer de prueba.",
        )
    t = FakeContext({("GET", url): body})
    request = PreparedRequest(
        method="GET",
        url=url,
        headers=(),
        body=None,
        timeouts=(1.0, 1.0, 1.0, 1.0),
        max_response_bytes=20,
        client="catalog",
    )
    async with t.open(request) as response:
        assert isinstance(response, TransportResponse) and response.status == 202
        assert tuple(v for k, v in response.headers if k.lower() == "x-a") == ("1", "2")
        assert json.loads(b"".join([part async for part in response.chunks])) == {
            "v": 1
        }
    await t.aclose()
    r.add(
        TransportResponse,
        ["", "status", "headers", "chunks"],
        "http-client/runtime",
        "open produjo TransportResponse 202. Las dos cabeceras X-A conservaron el orden y el iterador devolvió el cuerpo JSON completo dentro del contexto.",
    )


async def socket(r):
    import orionis

    sys.path.insert(0, str(Path(orionis.__file__).resolve().parents[1]))
    from tests.http.test_websocket import _ASGIPeer
    from orionis.http import (
        WebSocket,
        WebSocketMessage,
        WebSocketMessageType,
        WebSocketState,
    )
    from orionis.realtime import HubProtocol, BroadcastResult, Hub, HubContext
    from orionis.realtime.protocol import Ping

    slug = "realtime/websocket"
    peer = _ASGIPeer("/chat")
    peer.scope["headers"] = [(b"origin", b"https://example.test")]
    ws = peer.socket()
    assert (
        ws.path == "/chat"
        and ws.headers.get("origin") == "https://example.test"
        and ws.connectionState == WebSocketState.CONNECTING
    )
    assert isinstance(ws.routeParams(), dict) and not ws.routeParams()
    assert ws.state is ws.state and ws.supportsCloseDetails
    await ws.accept()
    assert ws.accepted and peer.sent[-1]["type"] == "websocket.accept"
    await ws.sendText("one")
    await ws.sendBytes(b"two")
    await ws.sendJson({"n": 3})
    await ws.send("four")
    assert peer.sent[-4:] == [
        {"type": "websocket.send", "text": "one"},
        {"type": "websocket.send", "bytes": b"two"},
        {"type": "websocket.send", "text": '{"n":3}'},
        {"type": "websocket.send", "text": "four"},
    ]
    await ws.close(1000, "bye")
    assert ws.closed and peer.sent[-1] == {
        "type": "websocket.close",
        "code": 1000,
        "reason": "bye",
    }
    r.add(
        WebSocket,
        ["path", "headers", "routeParams", "state", "supportsCloseDetails"],
        slug,
        "El peer ASGI expuso /chat, Origin, parámetros vacíos, el mismo objeto de estado y soporte de detalles de cierre.",
    )
    r.add(
        WebSocket,
        ["", "accept", "close", "accepted", "closed", "connectionState"],
        slug,
        "Se verificaron el estado inicial y los eventos de aceptación y cierre 1000 con razón bye.",
    )
    r.add(
        WebSocket,
        ["send", "sendBytes", "sendJson", "sendText"],
        slug,
        "Se verificaron los cuatro eventos ASGI emitidos: texto, bytes, JSON serializado y texto enviado por el método genérico.",
    )
    denied = _ASGIPeer(denial=True)
    await denied.socket().reject(403)
    assert any(evt.get("status") == 403 for evt in denied.sent)
    r.add(
        WebSocket,
        ["reject"],
        slug,
        "Con la extensión de denegación ASGI se observó la respuesta de rechazo HTTP con estado 403.",
    )
    one = WebSocketMessage(type=WebSocketMessageType.TEXT, data="one")
    two = WebSocketMessage(type=WebSocketMessageType.BYTES, data=b"two")
    assert (
        one.type == WebSocketMessageType.TEXT
        and one.isText()
        and one.text == "one"
        and two.bytes == b"two"
        and two.data == b"two"
    )
    r.add(
        WebSocketMessage,
        ["", "type", "data", "text", "bytes", "isText"],
        slug,
        "Se construyeron mensajes text y bytes, se contrastaron tipo, predicados y contenido original.",
    )
    r.add(
        WebSocketMessageType,
        [""],
        slug,
        "Los tipos TEXT y BYTES determinaron los accesores del mensaje y la representación exacta de los datos.",
    )
    for name in ("json", "msgpack"):
        codec = HubProtocol(name)
        encoded = codec.encode(Ping())
        assert isinstance(encoded, str if name == "json" else bytes)
        obj = codec.decode(
            WebSocketMessage(
                type=WebSocketMessageType.TEXT
                if name == "json"
                else WebSocketMessageType.BYTES,
                data=encoded,
            )
        )
        assert isinstance(obj, Ping)
    r.add(
        HubProtocol,
        ["", "encode", "decode"],
        "realtime/protocol-and-streaming",
        "Ping realizó ida y vuelta en los códecs JSON (texto) y MessagePack (bytes).",
    )
    result = BroadcastResult(sent=3, failed=1)
    assert (result.sent, result.failed) == (3, 1)
    r.add(
        BroadcastResult,
        ["", "sent", "failed"],
        "realtime/groups-and-deployment",
        "El resultado de difusión conserva por separado tres destinatarios enviados y uno fallido.",
    )
    ctx = HubContext(connection_id="id-1", socket=ws, user=None)
    assert ctx.connection_id == "id-1" and ctx.socket is ws and ctx.user is None
    r.add(
        HubContext,
        ["", "connection_id", "socket", "user"],
        "realtime/hubs-and-methods",
        "El contexto expuso id-1, la misma conexión ASGI y ausencia de usuario.",
    )
    hub = Hub()
    assert await hub.onConnect() is None and await hub.onDisconnect(1000, "bye") is None
    r.add(
        Hub,
        ["onConnect", "onDisconnect"],
        "realtime/routing-and-lifecycle",
        "Los dos hooks asíncronos nativos aceptaron sus argumentos (cierre 1000, bye) y terminaron con None.",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output
    r = Results()
    asyncio.run(requests(r))
    asyncio.run(socket(r))
    r.write(output)
    print(len(r.rows), "resultados de cliente y socket comprobados")
