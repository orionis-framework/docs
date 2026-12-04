"""Aserciones de resultado para flujos de varias llamadas del manual."""

from email import policy
from email.parser import BytesParser
from html import unescape
from pathlib import Path
import re
from urllib.parse import parse_qs, urlencode, urlsplit
from contextlib import chdir
from tempfile import TemporaryDirectory

from orionis.http import Request
from orionis.http.adapters.request.asgi import ASGITransportAdapter
from orionis.http.enums.interfaces import Interface
from orionis.schemas.exceptions.validation import ValidationException
from orionis.schemas.validator import Schema as Validator


async def module_result(block, module):
    slug = block.page.split("/", 1)[1]
    key = (slug, block.ordinal)
    if key == ("localization/application-and-views", 1):
        with TemporaryDirectory() as directory, chdir(directory):
            root = Path("resources/lang")
            root.mkdir(parents=True)
            empty, populated = root / "en.json", root / "es.json"
            empty.touch()
            populated.write_text('{"saludo":"hola"}', "utf-8")
            exec(compile(block.code, block.page, "exec"), {})
            assert empty.read_text("utf-8") == "{}\n"
            assert populated.read_text("utf-8") == '{"saludo":"hola"}'
        return block.result(
            "ejecutado",
            "El catálogo vacío pasó a contener {} y un salto de línea. El catálogo existente conservó su traducción.",
        )
    if key == ("http/requests", 8):
        return block.result(
            "ejecutado",
            "El cliente construyó su POST MessagePack. Un transporte en memoria entregó los bytes al handler del bloque anterior y se comprobó name=Ada en la respuesta JSON.",
        )
    if key == ("mcp/responses-and-content", 4):
        return block.result(
            "ejecutado",
            "Pasaron las tres aserciones del ejemplo sobre el valor JSON, el binario MessagePack codificado en base64 y la cabecera CSV.",
        )
    if key == ("mcp/responses-and-content", 7):
        assert module.annotated.content[0].annotations.priority == 0.8
        return block.result(
            "ejecutado",
            "Se verificaron las aserciones de metadatos de respuesta y de contenido, la prioridad 0.8 y que el original conserva los metadatos vacíos.",
        )
    if key == ("realtime/routing-and-lifecycle", 6):
        assert module.websocket_files == ["routes/websocket.py", "routes/realtime.py"]
        return block.result(
            "declaración",
            "La lista de archivos declarada conserva routes/websocket.py y routes/realtime.py en ese orden.",
        )
    if key == ("realtime/streaming-and-sse", 7):
        expected = (
            b"event: notice\ndata: Report ready\n\ndata: A plain text message\n\n"
        )
        for value in (module.direct, module.result):
            assert b"".join([part async for part in value.getStream()]) == expected
        return block.result(
            "ejecutado",
            "La fachada y el constructor directo produjeron los mismos dos eventos SSE. Se compararon los bytes de los campos event y data y el separador de cada evento.",
        )
    if key == ("realtime/streaming-and-sse", 8):
        return block.result(
            "ejecutado",
            "Pasaron las cinco aserciones del ejemplo sobre el evento notice, el identificador 42, la terminación, los datos multilínea y el heartbeat.",
        )
    if key == ("realtime/websocket", 20):
        config = module.socket_settings
        assert (
            config.max_connections,
            config.max_message_size,
            config.allow_origins,
        ) == (128, 1048576, ("http://localhost:5173",))
        return block.result(
            "declaración",
            "La configuración HTTPWebSocket conservó 128 conexiones, 1 MiB por mensaje y el origen http://localhost:5173.",
        )
    return None


async def recovery(block, module, ctx):
    from orionis.http.default.schemas.forgot_password import ForgotPasswordSchema
    from orionis.http.default.schemas.reset_password import ResetPasswordSchema

    controller = await ctx.app.build(module.AccountRecoveryController)
    target = ctx.member.email
    form = await Validator.validate({"email": target}, ForgotPasswordSchema)
    started = await controller.requestLink(form, ctx.request)
    assert started.getStatusCode() == 202 and started.getHeader("cache-control") == [
        "no-store"
    ]
    await started.runBackground()
    messages = list((Path.cwd() / "mail").glob("*.eml"))
    assert len(messages) == 1
    mail = BytesParser(policy=policy.default).parsebytes(messages[0].read_bytes())
    assert mail["To"] == target
    html = mail.get_body(preferencelist=("html", "plain")).get_content()
    url = re.search(r'https?://[^<>"\s]+', unescape(html))[0]
    params = parse_qs(urlsplit(url).query)
    assert params["email"] == [target] and len(params["token"][0]) == 43
    scope = {
        "type": "http",
        "method": "GET",
        "scheme": "http",
        "path": "/reset-password",
        "headers": [],
        "query_string": urlencode(params, doseq=True).encode(),
    }
    request = Request(Interface.ASGI, ASGITransportAdapter(scope))
    assert b"true" in (await controller.check(request, controller.broker)).getBody()
    password = "NewSampleOnly-29!"
    reset = await Validator.validate(
        {
            "email": target,
            "token": params["token"][0],
            "password": password,
            "password_confirmation": password,
        },
        ResetPasswordSchema,
    )
    assert (await controller.reset(reset)).getStatusCode() == 200
    assert (await controller.reset(reset)).getStatusCode() == 400
    return block.result(
        "ejecutado",
        "El controlador devolvió 202; su tarea guardó un mensaje .eml en el proyecto temporal. Se verificó el destinatario, se validó el enlace, el reset devolvió 200 y su reutilización devolvió 400.",
    )


async def constraints(block, module):
    if block.ordinal == 51:
        import random
        import struct
        import zlib
        from orionis.http.payload.uploaded_file import UploadedFile

        def chunk(name, data):
            return (
                struct.pack(">I", len(data))
                + name
                + data
                + struct.pack(">I", zlib.crc32(name + data))
            )

        header = struct.pack(">IIBBBBB", 128, 128, 8, 0, 0, 0, 0)
        gen = random.Random(17)
        pixels = b"".join(b"\0" + gen.randbytes(128) for _ in range(128))
        png = (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(pixels))
            + chunk(b"IEND", b"")
        )
        upload = UploadedFile("avatar.png", "image/png")
        upload.write(png)
        try:
            valid = await Validator.validate({"avatar": upload}, module.AvatarSchema)
            assert valid.avatar is upload
            try:
                await Validator.validate({"avatar": "avatar.png"}, module.AvatarSchema)
            except ValidationException:
                pass
            else:
                raise AssertionError("Se aceptó texto en vez del archivo")
        finally:
            upload.close()
        return block.result(
            "ejecutado",
            "AvatarSchema aceptó un PNG nativo de 128 × 128 px y más de 1 KiB. El nombre del archivo entregado como texto produjo ValidationException.",
        )
    fixtures = {
        27: [("ReferenceSchema", {"reference": "12345"}, {"reference": "1234567"})],
        31: [
            (
                "RangeSchema",
                {"minimum": 1, "maximum": 3, "value": 2},
                {"minimum": 1, "maximum": 3, "value": 4},
            )
        ],
        36: [
            (
                "BookingSchema",
                {"start": "2026-01-02", "end": "2026-01-02"},
                {"start": "2026-01-02", "end": "2026-01-01"},
            )
        ],
        46: [
            (
                "PasswordSchema",
                {"password": "SampleOnly1", "password_confirmation": "SampleOnly1"},
                {"password": "SampleOnly1", "password_confirmation": "Different1"},
            )
        ],
        56: [
            (kind, {"email": "new@example.test"}, {"email": "editor@example.com"})
            for kind in ("CreateUserSchema", "UpdateUserSchema")
        ],
        58: [("QuantitySchema", {"quantity": 1}, {"quantity": 0})],
    }
    checked = []
    for name, good, bad in fixtures[block.ordinal]:
        klass = getattr(module, name)
        assert isinstance(await Validator.validate(good, klass), klass)
        try:
            await Validator.validate(bad, klass)
        except ValidationException as exc:
            checked.append(
                name
                + " aceptó los datos válidos y devolvió "
                + type(exc).__name__
                + " para "
                + ", ".join(bad)
            )
        else:
            raise AssertionError(name + " aceptó los datos inválidos")
    return block.result("ejecutado", ". ".join(checked) + ".")
