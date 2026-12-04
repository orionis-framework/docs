"""Boot a disposable project and verify default account pages, MCP and hub lifecycle."""

import argparse
import asyncio
from dataclasses import replace
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from typing import get_protocol_members
from unittest.mock import AsyncMock

from comprobar_valores_web import Results
from comprobar_servidores_mcp import example


async def check_hub(app, r):
    from orionis.foundation.config.realtime.entities.realtime import RealtimeConfig
    from orionis.realtime import (
        Hub,
        HubClients,
        HubContext,
        HubGroups,
        HubProtocol,
        remote,
    )
    from orionis.realtime.connection import RealtimeConnection
    from orionis.realtime.contracts.connection import RealtimeConnectionLike
    from orionis.realtime.manager import ConnectionManager
    from orionis.realtime.metadata import compile_hub
    from orionis.realtime.protocol import Completion
    from orionis.realtime.runtime import HubRuntime
    from tests.http.test_websocket import _ASGIPeer

    class Room(Hub):
        @remote(name="greet")
        async def hello(self, name: str) -> str:
            return "Hello " + name

    peer = _ASGIPeer("/room")
    socket = peer.socket()
    await socket.accept()
    context = HubContext(connection_id="reader", socket=socket)
    codec = HubProtocol("json")
    manager = ConnectionManager(RealtimeConfig())
    connection = RealtimeConnection(context, Room, codec, manager.config)
    members = {
        "context",
        "hub",
        "protocol",
        "ready",
        "closing",
        "sendEncoded",
        "invoke",
    }
    assert get_protocol_members(RealtimeConnectionLike) == members
    assert (
        connection.context is context
        and connection.hub is Room
        and connection.protocol is codec
    )
    assert not connection.closing and not connection.ready
    manager.register(connection)
    try:
        async with app.beginScope() as scope:
            runtime = HubRuntime(app, manager, Room)
            runtime._bindContext(scope, connection)
            hub = await runtime._buildHub(connection)
            assert hub.context is context and hub.context.socket is socket
            assert isinstance(hub.clients, HubClients) and isinstance(
                hub.groups, HubGroups
            )
            assert compile_hub(Room)["greet"].method_name == "hello"
            assert await hub.hello("Ada") == "Hello Ada"
            await hub.groups.join("editors")
            assert manager.groupIds(Room, "editors") == ()
            connection.ready = True
            assert manager.groupIds(Room, "editors") == ("reader",)
            result = await hub.clients.group("editors").send("notice", 7)
            assert (result.sent, result.failed) == (1, 0)
            assert json.loads(peer.sent[-1]["text"]) == {
                "type": "send",
                "target": "notice",
                "args": [7],
            }
            await hub.groups.leave("editors")
            assert not manager.groupIds(Room, "editors")
            assert (await hub.clients.group("editors").send("notice", 8)).sent == 0
        await connection.sendEncoded("text sample")
        await connection.sendEncoded(b"bytes sample")
        assert peer.sent[-2:] == [
            {"type": "websocket.send", "text": "text sample"},
            {"type": "websocket.send", "bytes": b"bytes sample"},
        ]
        async with asyncio.timeout(2):
            pending = asyncio.create_task(connection.invoke("clientInfo", 5))
            while "text" not in peer.sent[-1]:
                await asyncio.sleep(0)
            envelope = json.loads(peer.sent[-1]["text"])
            assert (
                envelope["type"] == "invoke"
                and envelope["target"] == "clientInfo"
                and envelope["args"] == [5]
            )
            connection.complete(Completion(id=envelope["id"], result="read"))
            assert await pending == "read"
    finally:
        await connection.cleanup()
        manager.unregister(connection)
        await socket.close()
    assert connection.closing and not connection.ready
    slug = "realtime/groups-and-deployment"
    r.add(
        RealtimeConnectionLike,
        [""],
        slug,
        "Se contrastaron los siete miembros del protocolo con una conexión ASGI real. El registro entregó un evento al grupo, escribió texto y bytes y correlacionó una invocación.",
    )
    r.add(
        RealtimeConnectionLike,
        ["context", "hub", "protocol"],
        slug,
        "La conexión conservó el mismo HubContext, la clase de Hub de la ruta y el códec JSON suministrado, utilizados en la entrega al grupo.",
    )
    r.add(
        RealtimeConnectionLike,
        ["ready", "closing"],
        slug,
        "Antes de aceptar entregas ready y closing eran falsos. Con ready activo se entregó un evento. Después de cleanup quedó closing verdadero y ready falso.",
    )
    r.add(
        RealtimeConnectionLike,
        ["invoke"],
        slug,
        "invoke emitió clientInfo con argumento 5. El peer devolvió una finalización con su mismo id y el await obtuvo read.",
    )
    r.add(
        RealtimeConnectionLike,
        ["sendEncoded"],
        slug,
        "El peer ASGI recibió sendEncoded(str) y sendEncoded(bytes) como eventos websocket.send con el texto y los bytes originales.",
    )
    r.add(
        remote,
        [""],
        "realtime/hubs-and-methods",
        "El compilador registró el nombre público greet para el método Python hello. La invocación del método devolvió Hello Ada.",
    )
    r.add(
        HubGroups,
        ["", "join", "leave"],
        slug,
        "Unirse al grupo añadió reader al registro y entregó un evento. Tras leave, el registro quedó vacío y se observó una difusión con cero destinatarios.",
    )
    r.add(
        Hub,
        ["clients", "context", "groups"],
        "realtime/hubs-and-methods",
        "El runtime construyó el Hub en su scope. context conservó el socket, groups gestionó la pertenencia y clients envió al grupo un evento observado en el peer ASGI.",
    )


async def check(output):
    import orionis

    sys.path.insert(0, str(Path(orionis.__file__).resolve().parents[1]))
    from orionis import Application
    from orionis.encrypter.encrypter import Encrypter
    from orionis.encrypter.contracts.encrypter import IEncrypter
    from orionis.http import response, ResponseFactory
    from orionis.http.default.controllers.forgot_password_controller import (
        ForgotPasswordController,
    )
    from orionis.http.default.controllers.profile_controller import ProfileController
    from orionis.http.default.schemas.forgot_password import ForgotPasswordSchema
    from orionis.http.default.schemas.reset_password import ResetPasswordSchema
    from orionis.schemas.validator import Schema as Validator
    from orionis.schemas.exceptions.validation import ValidationException
    from orionis.mcp import McpState, McpRequest, Tool, Server
    from orionis.mcp.server.compiler import compile_server
    from orionis.mcp.contracts.event_bus import IMcpEventBus
    from orionis.mcp.contracts.manager import IMcpManager
    from orionis.mcp.manager import McpManager
    from orionis.mcp.protocol.requests import SubscriptionFilter
    from orionis.mcp.subscriptions.event_bus import InMemoryMcpEventBus

    r = Results()
    base = Path.cwd()
    for name, html in [
        ("auth/forgot-password", "forgot page"),
        ("auth/reset-password", "{{ valid }}|{{ email }}|{{ token }}"),
        ("profile/index", "{{ user.name }} ({{ user.email }})"),
    ]:
        page = base / "resources/views" / (name + ".html")
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text(html, "utf-8")
    app = Application(base_path=base)
    app.withConfigApp(key=secrets.token_bytes(32), cipher="AES-256-GCM")
    app.create()
    await app.boot()
    try:
        assert (await response.view("auth.forgot-password")).getBody() == b"forgot page"
        r.add(
            ResponseFactory,
            ["view"],
            "views/rendering-templates",
            "La fábrica pública resolvió auth.forgot-password en el proyecto temporal. Al esperar view() devolvió HTML con el cuerpo exacto de esa plantilla.",
        )
        crypt = await app.make(IEncrypter)
        secret = crypt.encrypt("state sample")
        assert (
            isinstance(crypt, Encrypter)
            and secret != "state sample"
            and crypt.decrypt(secret) == "state sample"
        )
        r.add(
            Encrypter,
            [""],
            "cryptography/encryption/encrypting-values",
            "IEncrypter resolvió la clase concreta. Un texto cifrado con clave GCM temporal difirió del original y pudo recuperarse.",
        )
        state = await app.make(McpState)
        request = McpRequest(
            id=3, method="tools/call", server_id="store", arguments={"item": "A"}
        )
        ciphertext = state.seal(request, {"phase": 2}, ttl=30)
        assert isinstance(ciphertext, str) and state.open(
            replace(request, request_state=ciphertext)
        ) == {"phase": 2}
        r.add(
            McpState,
            ["", "seal"],
            "mcp/advanced-workflows",
            "El servicio inyectado selló la fase 2 con TTL de 30 s. Una continuación del mismo método y argumentos recuperó exactamente ese diccionario.",
        )
        assert isinstance(await app.make(IMcpManager), McpManager)
        r.add(
            IMcpManager,
            [""],
            "mcp/servers-and-routes",
            "El contenedor arrancado resolvió el contrato IMcpManager a la implementación McpManager.",
        )
        for lang in ("en", "es"):
            sample = example(
                lang, "mcp/responses-and-content", "class PublicCatalogResource"
            )

            class Store(Server):
                name = "store"
                tools = (sample.StoreHoursTool,)

            registered = compile_server(Store).tools["store-hours"]
            annotations = json.loads(bytes(registered.metadata))["annotations"]
            assert issubclass(sample.StoreHoursTool, Tool)
            assert (
                annotations["readOnlyHint"]
                and not annotations["destructiveHint"]
                and annotations["idempotentHint"]
                and not annotations["openWorldHint"]
            )
        r.add(
            Tool,
            ["", "annotations"],
            "mcp/responses-and-content",
            "La Tool del ejemplo EN/ES produjo en su catálogo readOnlyHint e idempotentHint verdaderos, y destructiveHint y openWorldHint falsos.",
        )
        bus = InMemoryMcpEventBus()
        assert isinstance(bus, IMcpEventBus)
        iterator = bus.listen(Store, SubscriptionFilter(toolsListChanged=True))
        await bus.publish(Store, "notifications/tools/list_changed")
        assert await asyncio.wait_for(anext(iterator), 2) == (
            "notifications/tools/list_changed",
            None,
        )
        await bus.shutdown()
        assert await asyncio.wait_for(anext(iterator, "end"), 2) == "end"
        r.add(
            IMcpEventBus,
            ["listen", "publish", "shutdown"],
            "mcp/advanced-workflows",
            "La suscripción filtrada recibió exactamente el cambio de herramientas publicado para su servidor. shutdown terminó su iterador.",
        )
        recovery = ForgotPasswordController()
        index = await recovery.index()
        assert index.getBody() == b"forgot page"
        good = await Validator.validate(
            {"email": "ada@example.test"}, ForgotPasswordSchema
        )
        try:
            await Validator.validate({"email": "x"}, ForgotPasswordSchema)
        except ValidationException:
            pass
        else:
            raise AssertionError("Invalid email")
        r.add(
            ForgotPasswordSchema,
            [""],
            "authentication/account-recovery",
            "El esquema de recuperación aceptó ada@example.test y rechazó x con ValidationException.",
        )
        bad = SimpleNamespace(
            queryParams={}, baseUrl="http://localhost", data=AsyncMock(return_value={})
        )
        broker = SimpleNamespace(valid=AsyncMock(return_value=False), issue=AsyncMock())
        sent = await recovery.sendResetLinkEmail(good, bad, broker)
        assert sent.getHeader("location") == [
            "/forgot-password"
        ] and sent.getStatusCode() in (302, 303)
        assert sent.getHeader("cache-control") == ["no-store"] and sent.getHeader(
            "referrer-policy"
        ) == ["no-referrer"]
        broker.issue.assert_not_awaited()
        form = await recovery.showResetForm(bad, broker)
        reset = await recovery.resetPassword(bad, broker)
        assert (
            form.getStatusCode() == reset.getStatusCode() == 400
            and form.getBody() == reset.getBody() == b"False||"
        )
        slug = "authentication/account-recovery"
        r.add(
            ForgotPasswordController,
            ["", "index"],
            slug,
            "El controlador integrado renderizó la plantilla auth.forgot-password de la aplicación temporal.",
        )
        r.add(
            ForgotPasswordController,
            ["sendResetLinkEmail"],
            slug,
            "La solicitud devolvió una redirección privada hacia /forgot-password antes de ejecutar la emisión o enviar correo; se verificó que broker.issue aún no había sido awaited.",
        )
        r.add(
            ForgotPasswordController,
            ["showResetForm", "resetPassword"],
            slug,
            "Las dos acciones con enlace o datos ausentes devolvieron 400, marcaron el formulario inválido y dejaron vacíos correo y token.",
        )
        data = {
            "email": "ada@example.test",
            "token": "a" * 43,
            "password": "Orionis8Demo",
            "password_confirmation": "Orionis8Demo",
        }
        assert isinstance(
            await Validator.validate(data, ResetPasswordSchema), ResetPasswordSchema
        )
        try:
            await Validator.validate(
                dict(data, password_confirmation="Mismatch7"), ResetPasswordSchema
            )
        except ValidationException:
            pass
        else:
            raise AssertionError("Mismatched confirmation")
        r.add(
            ResetPasswordSchema,
            [""],
            slug,
            "El esquema de recuperación aceptó los cuatro campos y rechazó una confirmación que difería de la contraseña.",
        )
        auth = SimpleNamespace(
            user=lambda: SimpleNamespace(
                name="Ada", email="ada@example.test", private="hidden"
            )
        )
        profile = ProfileController()
        details = await profile.index(auth)
        assert details.getBody() == b"Ada (ada@example.test)"
        identities = SimpleNamespace(validateCredentials=AsyncMock(return_value=False))
        hashing = AsyncMock()
        denied = await profile.changePassword(
            SimpleNamespace(current_password="incorrect"), auth, identities, hashing
        )
        assert denied.getHeader("location") == [
            "/profile"
        ] and "current_password" in repr(denied.getFlashData())
        r.add(
            ProfileController,
            ["", "index"],
            "authentication/session-authentication",
            "Con el módulo app.models.user del starter presente y una identidad de prueba, index renderizó el nombre y el correo en la plantilla profile.index.",
        )
        r.add(
            ProfileController,
            ["changePassword"],
            "authentication/session-authentication",
            "Cuando el proveedor rechazó la credencial actual, el controlador redirigió a /profile con un error de current_password.",
        )
        await check_hub(app, r)
    finally:
        await app.aclose()
    r.write(output)
    print(len(r.rows), "símbolos verificados en aplicación temporal")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=lambda v: Path(v).resolve())
    parser.add_argument("--fixture", action="store_true")
    a = parser.parse_args()
    if a.fixture:
        asyncio.run(check(a.output))
    else:
        env = {
            k: v
            for k, v in os.environ.items()
            if k.upper()
            in {
                "PATH",
                "SYSTEMROOT",
                "TEMP",
                "TMP",
                "USERPROFILE",
                "APPDATA",
                "LOCALAPPDATA",
                "COMSPEC",
            }
        }
        with TemporaryDirectory(prefix="orionis-docs-integracion-") as tmp:
            subprocess.run(
                [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-B",
                    str(Path(__file__).resolve()),
                    str(a.output),
                    "--fixture",
                ],
                cwd=tmp,
                env=env,
                check=True,
            )
