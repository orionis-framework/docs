"""Controlled HTTP, websocket, SSE and MCP operations against release implementations."""

import argparse
import asyncio
from base64 import b64decode
from pathlib import Path
from tempfile import TemporaryDirectory

from comprobar_valores_web import Results


def outbound(r):
    from orionis.http.client.response import ClientResponse
    from orionis.http.client.exceptions import HttpStatusException

    hdr = (("X-Demo", "A"), ("x-demo", "B"))
    raw = b'{"a":{"n":3}}'
    obj = ClientResponse(202, hdr, raw)
    slug = "http-client/responses"
    for name, expected, args in [
        ("body", raw, ()),
        ("text", raw.decode(), ()),
        ("json", 3, ("a.n",)),
        ("header", "A", ("X-DEMO",)),
        ("headerValues", ("A", "B"), ("X-DEMO",)),
        ("headers", hdr, ()),
    ]:
        assert getattr(obj, name)(*args) == expected
        r.add(
            ClientResponse,
            [name],
            slug,
            f"ClientResponse(202, cabeceras X-Demo repetidas, cuerpo JSON): {name}{args!r} devolvió {expected!r}.",
        )
    statuses = (200, 202, 301, 404, 502)
    truth = {
        "ok": [True, False, False, False, False],
        "successful": [True, True, False, False, False],
        "failed": [False, False, False, True, True],
        "serverError": [False, False, False, False, True],
        "clientError": [False, False, False, True, False],
        "status": list(statuses),
    }
    for name, expected in truth.items():
        values = [getattr(ClientResponse(code, (), b""), name)() for code in statuses]
        assert values == expected
        r.add(
            ClientResponse,
            [name],
            slug,
            f"Para 200/202/301/404/502 se contrastó que {name} devuelve {expected}.",
        )
    assert obj.throw() is obj
    try:
        ClientResponse(503, (), b"").throw()
    except HttpStatusException:
        r.add(
            HttpStatusException,
            [""],
            slug,
            "Una respuesta 503 produjo HttpStatusException al llamar throw().",
        )
    else:
        raise AssertionError("Expected HTTP error")
    r.add(
        ClientResponse,
        ["", "throw"],
        slug,
        "throw devolvió la misma respuesta en 202 y lanzó HttpStatusException en 503.",
    )


async def server(r):
    from orionis.http import (
        response,
        ResponseFactory,
        ResponseTemplate,
        HTMLResponse,
        PlainTextResponse,
        JSONResponse,
        RedirectResponse,
        EventStreamResponse,
        FileResponse,
        StreamingResponse,
        ServerSentEvent,
    )
    from orionis.http.responses import Response
    from orionis.http.enums import HTTPStatus

    slug = "http/responses"
    for name, args, cls, expected in (
        ("text", ("test",), PlainTextResponse, b"test"),
        ("html", ("<b>A</b>",), HTMLResponse, b"<b>A</b>"),
        ("json", ({"x": 1},), JSONResponse, b'{"x":1}'),
        ("make", (b"raw",), Response, b"raw"),
        ("noContent", (), Response, b""),
    ):
        item = getattr(response, name)(*args)
        assert isinstance(item, cls) and (item.getBody() or b"") == expected
        if name == "noContent":
            assert item.getStatusCode() == 204
        r.add(
            ResponseFactory,
            [name],
            slug,
            f"response.{name} creó {type(item).__name__} con cuerpo {expected!r} y estado {item.getStatusCode()}.",
        )
        r.add(
            cls,
            [""],
            slug,
            f"El constructor de fábrica response.{name} produjo esta clase con el cuerpo y el estado esperados.",
        )
    assert isinstance(response, ResponseFactory)
    r.add(
        ResponseFactory,
        [""],
        slug,
        "La instancia pública response es ResponseFactory y creó cinco respuestas de contenido o estado esperado.",
    )
    r.add(
        "orionis.http.factory.response",
        [""],
        slug,
        "La instancia pública es ResponseFactory. Sus constructores devolvieron cuerpo textual, JSON, HTML y una respuesta vacía.",
    )
    assert HTTPStatus.CREATED.value == 201
    r.add(
        HTTPStatus,
        [""],
        slug,
        "HTTPStatus.CREATED resultó equivalente al estado numérico 201.",
    )
    redirect = response.redirect("/next")
    assert isinstance(redirect, RedirectResponse) and redirect.getHeader(
        "location"
    ) == ["/next"]
    assert redirect.withStatusCode(307).getStatusCode() == 307
    r.add(
        ResponseFactory,
        ["redirect"],
        slug,
        "La respuesta redirige a /next mediante la cabecera Location.",
    )
    r.add(
        RedirectResponse,
        ["", "withStatusCode"],
        slug,
        "La redirección conserva Location=/next y admite estado de redirección 307.",
    )
    template = ResponseTemplate("café", status_code=201, media_type="text/x-demo")
    item = template.make()
    assert (
        template.body == "café".encode()
        and template.status_code == 201
        and template.media_type == "text/x-demo"
    )
    assert (
        item.getBody() == template.body
        and item.getMediaType() == template.media_type
        and item.getStatusCode() == template.status_code
    )
    r.add(
        ResponseTemplate,
        ["", "make", "body", "status_code", "media_type"],
        slug,
        "make conservó los bytes UTF-8 de café, estado 201 y el tipo text/x-demo configurados en ResponseTemplate.",
    )
    with TemporaryDirectory(prefix="orionis-docs-file-") as scratch:
        dest = Path(scratch) / "report.txt"
        dest.write_bytes(b"abc")
        for name in ("file", "download"):
            file = getattr(response, name)(dest)
            assert (
                isinstance(file, FileResponse)
                and file.getFileSize() == 3
                and file.getPath() == dest
            )
            r.add(
                ResponseFactory,
                [name],
                slug,
                f"response.{name} devolvió FileResponse para un archivo temporal de tres bytes.",
            )
        r.add(
            FileResponse,
            ["", "getFileSize", "getPath"],
            slug,
            "La respuesta señaló el Path temporal exacto y comunicó el tamaño real de tres bytes.",
        )
    stream = response.stream([b"x", b"y"])
    assert isinstance(stream, StreamingResponse)
    result = stream.getStream()
    chunks = (
        [part async for part in result]
        if hasattr(result, "__aiter__")
        else list(result)
    )
    assert chunks == [b"x", b"y"]
    r.add(
        StreamingResponse,
        [""],
        slug,
        "Su stream devolvió los dos fragmentos de bytes en orden.",
    )
    r.add(
        ResponseFactory,
        ["stream"],
        slug,
        "response.stream([b'x', b'y']) produjo los dos fragmentos en orden.",
    )
    sse = ServerSentEvent(
        comment="probe", event="item", id="7", retry=500, data="one\r\ntwo"
    )
    encoded = b": probe\nevent: item\nid: 7\nretry: 500\ndata: one\ndata: two\n\n"
    assert sse.encode() == encoded
    r.add(
        ServerSentEvent,
        ["", "encode", "comment", "event", "id", "retry", "data"],
        "realtime/streaming-and-sse",
        "Los cinco campos se codificaron en bytes SSE: comentario, evento item, id 7, retry 500 y dos líneas data normalizadas, seguidas de una línea vacía.",
    )
    eventstream = response.eventStream([sse])
    assert isinstance(eventstream, EventStreamResponse)
    assert [part async for part in eventstream.getStream()] == [encoded]
    assert any(
        v.lower().startswith("text/event-stream")
        for k, v in eventstream.getStringHeaders()
        if k.lower() == "content-type"
    )
    assert any(
        v.lower().startswith(b"text/event-stream")
        for k, v in eventstream.getRawHeaders()
        if k.lower() == b"content-type"
    )
    r.add(
        EventStreamResponse,
        ["", "getStream", "getRawHeaders", "getStringHeaders"],
        "realtime/streaming-and-sse",
        "El stream entregó un único evento binario completo y expuso Content-Type text/event-stream en cabeceras de texto y bytes.",
    )
    r.add(
        ResponseFactory,
        ["eventStream"],
        "realtime/streaming-and-sse",
        "response.eventStream entregó un evento completo, con terminador y cabecera de tipo SSE.",
    )


def mcp(r):
    from orionis.mcp import McpResponse, ContentAnnotations, McpRequest

    slug = "mcp/responses-and-content"
    obj = McpResponse.text("ready")
    assert obj.content[0].text == "ready" and not obj.is_error
    r.add(
        McpResponse,
        ["", "text", "content"],
        slug,
        "text('ready') produjo un bloque con el texto ready y sin marcar error.",
    )
    for name, mime in (("audio", "audio/wav"), ("image", "image/png")):
        block = getattr(McpResponse, name)(b"x", mime).content[0]
        assert b64decode(block.data) == b"x" and block.mimeType == mime
        r.add(
            McpResponse,
            [name],
            slug,
            f"Se decodificó el valor Base64 de vuelta al byte x y se conservó {mime} en el bloque.",
        )
    assert (
        McpResponse.error("bad").is_error
        and McpResponse.error("bad").content[0].text == "bad"
    )
    r.add(
        McpResponse,
        ["error", "is_error"],
        slug,
        "error('bad') señaló is_error y conservó el mensaje bad.",
    )
    assert McpResponse.structured({"k": 1}).structured_content == {"k": 1}
    r.add(
        McpResponse,
        ["structured", "structured_content"],
        slug,
        "structured conservó el objeto {'k': 1} como contenido estructurado.",
    )
    annotated = obj.withAnnotations(ContentAnnotations(priority=0.5))
    assert annotated.content[0].annotations.priority == 0.5
    assert obj.withMeta({"n": 2}).meta == {"n": 2} and not obj.meta
    assert obj.withContentMeta({"n": 3}).content[0].meta == {"n": 3}
    assert (
        obj.asAssistant().role == "assistant"
        and obj.asAssistant().asUser().role == "user"
    )
    r.add(
        McpResponse,
        ["withAnnotations"],
        slug,
        "withAnnotations propagó priority=0.5 al bloque.",
    )
    r.add(
        McpResponse,
        ["meta", "withMeta", "withContentMeta"],
        slug,
        "withMeta añadió n=2 a la respuesta nueva y withContentMeta añadió n=3 al bloque. La respuesta inicial no tenía metadatos.",
    )
    r.add(
        McpResponse,
        ["role", "asAssistant", "asUser"],
        slug,
        "El rol pasó a assistant al usar asAssistant y volvió a user con asUser.",
    )
    progress = McpResponse.progress(2, 5, "done").progress_update
    assert (progress.current, progress.total, progress.message) == (2, 5, "done")
    r.add(
        McpResponse,
        ["progress", "progress_update"],
        slug,
        "La actualización conserva los valores current=2, total=5 y message=done.",
    )
    resource = (
        McpResponse.resource("app://sample", "OK", "text/plain").content[0].resource
    )
    assert resource.uri == "app://sample" and resource.text == "OK"
    link = McpResponse.resourceLink("app://sample", "Sample").content[0]
    assert link.uri == "app://sample" and link.name == "Sample"
    r.add(
        McpResponse,
        ["resource"],
        slug,
        "El bloque embebido conserva app://sample y el cuerpo de texto OK.",
    )
    r.add(
        McpResponse,
        ["resourceLink"],
        slug,
        "El enlace conserva el URI app://sample y el nombre Sample.",
    )
    input_values = dict(
        id=7,
        method="tools/call",
        server_id="local",
        meta={
            "io.modelcontextprotocol/clientCapabilities": {"extensions": {"demo": {}}}
        },
        arguments={"a": 4},
        params={"key": 2},
        uri_variables={"id": "3"},
        uri="app://sample",
        input_responses={"x": True},
        request_state="state",
        transport="stdio",
    )
    req = McpRequest(**input_values)
    for name, val in input_values.items():
        assert getattr(req, name) == val
        r.add(
            McpRequest,
            [name],
            "mcp/tools",
            f"Al construir el contexto stdio se preservó el argumento {name}; se comparó su valor con el suministrado por el escenario.",
        )
    assert (
        req.native_request is None
        and req.identity is None
        and req.authentication.isGuest
        and "demo" in req.clientCapabilities["extensions"]
    )
    try:
        req.arguments["a"] = 5
    except TypeError:
        pass
    else:
        raise AssertionError("McpRequest arguments must be immutable")
    r.add(
        McpRequest,
        ["", "native_request", "identity", "authentication", "clientCapabilities"],
        "mcp/tools",
        "Contexto stdio sin petición HTTP ni identidad, con autenticación invitada y capacidad demo recuperada desde meta. Los argumentos rechazaron una mutación.",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    r = Results()
    outbound(r)
    asyncio.run(server(r))
    mcp(r)
    r.write(args.output)
    print(len(r.rows), "resultados HTTP, SSE y MCP comprobados")
