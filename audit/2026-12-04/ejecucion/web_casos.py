"""Fixtures locales para ejercer los objetos definidos por los bloques, sin reescribir el código Markdown."""

import ast
import asyncio
from datetime import date, datetime, UTC
from decimal import Decimal
import inspect
import json
from pathlib import Path
import re
from types import NoneType, UnionType
from typing import Annotated, Literal, Union, get_args, get_origin, get_type_hints
from uuid import UUID

import httpx
import msgspec
from comun import DOCS, page_blocks
from orionis.http import Request, Response, WebSocket, response
from orionis.http.adapters.request.asgi import ASGITransportAdapter
from orionis.http.enums.interfaces import Interface
from orionis.mcp import McpRequest
from orionis.schemas import Schema
from orionis.schemas.validator import Schema as Validator
from orionis.session.contracts.session import ISession
from orionis.session.session import Session
from orionis.test import TestCase


def install(fixture):
    # Use templates from the relevant guides when the author identifies their path.
    root = Path.cwd() / "resources/views"
    root.mkdir(parents=True, exist_ok=True)
    for page in sorted({b.page for b in fixture.blocks}):
        text = (DOCS / (page + ".md")).read_text("utf-8")
        for match in re.finditer(
            r"^\x60{3}(?:jinja2?|html)\n(.*?)^\x60{3}", text, re.M | re.S
        ):
            intro = text[: match.start()].rsplit("\x60\x60\x60", 1)[-1]
            found = re.findall(r"resources/views/([\w./-]+\.html)", intro)
            if found:
                target = root / found[-1]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(match[1], "utf-8")
    fixtures = {
        "draft/edit": "Draft {{ draft }}",
        "responses/preview": "{{ product.id }} {{ product.name }}",
        "errors/denied": "denied",
        "reports/summary": "{{ count }}",
        "layouts/auth": "{% block auth_heading %}{% endblock %}{% block auth_form %}{% endblock %}",
        "dashboard": "Dashboard",
        "layouts/base": "Layout",
        "partials/menu": "Menu",
        "emails/reset-password": "{{ reset_url }}",
    }
    for name, content in fixtures.items():
        target = root / (name + ".html")
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, "utf-8")
    lang = Path.cwd() / "resources/lang"
    lang.mkdir(exist_ok=True, parents=True)
    for code in ("en", "es"):
        (lang / (code + ".json")).write_text(
            json.dumps(
                {
                    "Contact support": "Contact support"
                    if code == "en"
                    else "Contactar soporte",
                    "Welcome, :name": "Welcome, :name"
                    if code == "en"
                    else "Bienvenido, :name",
                }
            ),
            "utf-8",
        )
    for page in (
        "localization/application-and-views",
        "localization/translating-content",
        "localization/messages-and-locales",
    ):
        text = (DOCS / fixture.locale / (page + ".md")).read_text("utf-8")
        for match in re.finditer(r"^\x60{3}json\n(.*?)^\x60{3}", text, re.M | re.S):
            before = text[: match.start()].rsplit("\x60\x60\x60", 1)[-1]
            paths = re.findall(r"(resources/lang/[\w/.-]+\.json)", before)
            if paths:
                data = json.loads(match[1])
                dest = Path(paths[-1])
                dest.parent.mkdir(parents=True, exist_ok=True)
                old = json.loads(dest.read_text("utf-8")) if dest.exists() else {}
                dest.write_text(json.dumps({**old, **data}), "utf-8")
    fixture.loop.run(prepare_services(fixture))
    for block in fixture.blocks:
        for address in re.findall(r"[\"'](routes/[\w./-]+\.py)[\"']", block.code):
            path = Path.cwd() / address
            path.parent.mkdir(exist_ok=True, parents=True)
            path.touch()


async def prepare_services(fixture):
    from app.models.user import User
    from database.schemas.users_v1 import USERS_V1
    from orionis.auth.authorization.schema import build_authorization_tables
    from orionis.auth.passwords.schema import build_password_reset_table
    from orionis.auth.tokens.schema import build_tokens_table
    from orionis.auth.authorization.registrar import PermissionRegistrar
    from orionis.support.facades import Schema as Migration, Storage, Hash

    models = [
        USERS_V1,
        *build_authorization_tables(),
        build_tokens_table(fixture.app.config("auth.tokens.table")),
        build_password_reset_table("password_reset_tokens"),
    ]
    for model in models:
        await Migration.createFromDefinition(model)
    hashed = await Hash.make("TestOnly-14Ada!")
    owner = await User.create(
        {
            "name": "Editor",
            "email": "editor@example.com",
            "password": hashed,
            "active": True,
        }
    )
    member = await User.create(
        {
            "name": "Member",
            "email": "member@example.com",
            "password": hashed,
            "active": True,
        }
    )
    fixture.owner = owner
    fixture.member = member
    registrar = await fixture.app.make(PermissionRegistrar)
    for permission in (
        "articles.publish",
        "articles.view",
        "reports.export",
        "users.manage-access",
        "tokens.issue",
        "reports.read",
        "users.view",
        "users.update",
        "users.create",
    ):
        await registrar.givePermissionTo(owner, permission)
    for disk, path, payload in [
        ("local", "brand/logo.png", b"\x89PNG\r\n\x1a\n"),
        ("local", "brand/welcome.wav", b"RIFF"),
        ("public", "js/orionis-realtime.js", b"export default {}"),
    ]:
        await Storage.disk(disk).put(path, payload)


def urllib_response(fixture, block, request):
    import io

    use = page_blocks(block.page)[6]
    handler = fixture.load(use).preview_msgpack
    assert request.get_method() == "POST" and request.full_url.endswith(
        "/payloads/msgpack"
    )
    inbound = build_request(
        use, {"content": request.data, "headers": dict(request.header_items())}
    )
    result = fixture.loop.run(handler(inbound))
    assert json.loads(result.getBody())["value"]["name"] == "Ada"
    return io.BytesIO(result.getBody())


def build_request(block, extra=None):
    n = block.ordinal if block.page.endswith("/http/requests") else 0
    packet = {
        "name": "Ada",
        "email": "ada@example.test",
        "age": 24,
        "title": "Draft",
        "body": "Example body",
        "theme": "dark",
        "locale": "es",
    }
    options = {"json": packet}
    if "/sessions" in block.page:
        options = {"data": {**packet, "theme": "dark", "content": "Sample content"}}
    if n == 3:
        options = {"json": [1, 2]}
    if n == 4:
        options = {
            "content": b"label=a&label=b",
            "headers": {"Content-Type": "application/x-www-form-urlencoded"},
        }
    if n in (5, 6):
        options = {
            "files": {"attachment": ("demo.txt", b"Ada", "text/plain")},
            "data": {"title": "Example", "label": "orionis"},
        }
    if n in (7, 8):
        options = {
            "content": msgspec.msgpack.encode(
                {"name": "Ada", "tags": ["python", "api"]}
            ),
            "headers": {"Content-Type": "application/msgpack"},
        }
    if n == 9:
        options = {
            "content": b"<demo><name>Ada</name><item>A</item></demo>",
            "headers": {"Content-Type": "application/xml"},
        }
    if n in (10, 11, 12):
        options = {
            "content": b"demo",
            "headers": {
                "Content-Type": "text/plain" if n == 10 else "application/octet-stream"
            },
        }
    if n == 14:
        options = {
            "content": b'{"name":"Ada"}',
            "headers": {"Content-Type": "application/vnd.example+json"},
        }
    if extra is not None:
        options = extra
    message = httpx.Request(
        "POST", "http://localhost/demo?tag=python&tag=&page=", **options
    )
    scope = {
        "type": "http",
        "method": "POST",
        "scheme": "http",
        "server": ("localhost", 80),
        "client": ("127.0.0.1", 1234),
        "path": "/demo",
        "http_version": "1.1",
        "query_string": b"tag=python&tag=&page=",
        "headers": message.headers.raw,
    }
    payload = message.read()

    async def receive():
        return {"type": "http.request", "body": payload, "more_body": False}

    result = Request(
        Interface.ASGI,
        ASGITransportAdapter(scope),
        receive_or_protocol=receive,
        params={"item_id": 7, "room": "lobby", "language": "es", "report_id": 7},
    )
    result.state.client_id = "example-client"
    return result


def simple(annotation, name):
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin is Annotated:
        return simple(args[0], name)
    if origin is Literal:
        return args[0]
    if origin in (Union, UnionType):
        return simple(next(x for x in args if x is not NoneType), name)
    sample = {
        "email": "ada@example.test",
        "password": "TestOnly-14Ada!",
        "password_confirmation": "TestOnly-14Ada!",
        "current_password": "TestOnly-14Ada!",
        "locale": "es",
        "language": "es",
        "room": "lobby",
        "name": "Ada",
        "country": "CO",
        "field": "name",
        "target": "echo",
        "code": "Sample",
        "host": "localhost",
        "url": "https://example.test",
        "text": "Sample",
        "label": "Sample",
        "currency": "USD",
        "role": "editor",
        "permission": "read",
        "extension": ".txt",
        "style": "friendly",
    }
    sample.update(reference="ord-sample", token="t" * 43)
    if annotation is str or annotation is inspect.Parameter.empty and name in sample:
        return sample.get(name, "Sample")
    if annotation is int:
        return {"age": 24, "quantity": 4, "count": 2}.get(name, 7)
    if annotation is object:
        return {
            "value": 4,
            "instance": {},
            "data": {"name": "Ada", "email": "ada@example.test", "age": 24},
        }.get(name, 4)
    if annotation is UUID:
        return UUID(int=7)
    if origin is tuple:
        return ("editor",)
    if origin is type:
        return args[0]
    if annotation is float:
        return 1.5
    if annotation is bool:
        return True
    if annotation is bytes:
        return b"sample"
    if annotation is date:
        return date(2026, 1, 1)
    if annotation is datetime:
        return datetime(2026, 1, 1, tzinfo=UTC)
    if annotation is Decimal:
        return Decimal("2.50")
    if origin is list or annotation is list:
        return [simple(args[0], name)] if args else []
    if origin is dict or annotation is dict:
        return {"name": "Ada", "email": "ada@example.test", "quantity": 4, "age": 24}
    if inspect.isclass(annotation) and issubclass(annotation, Schema):
        return schema_data(annotation)
    raise LookupError(
        f"Se requiere un valor de {name} con tipo {getattr(annotation, '__name__', str(annotation))}"
    )


def schema_data(kind):
    supplied = {}
    for field in msgspec.structs.fields(kind):
        if field.required:
            supplied[field.encode_name] = simple(field.type, field.name)
    return supplied


async def value(ctx, annotation, name):
    from orionis.auth.contracts import IAuthenticationContext
    from orionis.realtime import HubContext
    from orionis.auth.contracts import IAuthenticatable, IAuthorizable
    from orionis.http.adapters.request.contracts.transport import TransportAdapter

    if (
        annotation in (IAuthenticatable, IAuthorizable)
        or name in ("member", "user")
        and getattr(annotation, "__name__", "") == "User"
    ):
        return ctx.owner
    if name == "user_id":
        return ctx.member.getAuthIdentifier()
    if annotation is TransportAdapter:
        return ASGITransportAdapter(
            {
                "type": "http",
                "method": "GET",
                "path": "/feed",
                "scheme": "http",
                "headers": [],
            }
        )
    if annotation is Exception:
        return ValueError("sample")
    if name == "request" and Request in get_args(annotation):
        return ctx.request
    if name == "response" and annotation is Response:
        return response.json({"ok": True})
    if name == "queue":
        queue = asyncio.Queue()
        for i in range(8):
            queue.put_nowait("notice")
        return queue
    if (
        inspect.isclass(annotation)
        and issubclass(annotation, msgspec.Struct)
        and not issubclass(annotation, Schema)
    ):
        supplied = {
            f.name: ({} if f.name == "meta" else simple(f.type, f.name))
            for f in msgspec.structs.fields(annotation)
            if f.required
        }
        return annotation(**supplied)
    if (
        annotation is Request
        or name == "request"
        and annotation is inspect.Parameter.empty
    ):
        return ctx.request
    if annotation is WebSocket or name == "socket":
        return ctx.socket
    if annotation is HubContext:
        return ctx.hub_context
    if annotation is McpRequest:
        return McpRequest(
            id=7,
            method="tools/call",
            server_id="demo",
            arguments={"name": "Ada"},
            params={"argument": {"name": "name", "value": "A"}},
        )
    if annotation is ISession or name == "session":
        return ctx.session
    if name in ("call_next", "next", "handler"):

        async def next_handler(*args, **kwargs):
            return response.json({"ok": True})

        return next_handler
    if inspect.isclass(annotation) and issubclass(annotation, Schema):
        values = schema_data(annotation)
        return await Validator.validate(values, annotation)
    try:
        return simple(annotation, name)
    except LookupError:
        if annotation is inspect.Parameter.empty:
            raise
        if annotation is IAuthenticationContext or inspect.isclass(annotation):
            return await ctx.app.make(annotation)
        raise


async def call(fn, ctx):
    try:
        hints = get_type_hints(fn)
    except (NameError, TypeError):
        hints = {}
    kwargs = {}
    for p in inspect.signature(fn).parameters.values():
        if p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD) or p.default is not p.empty:
            continue
        kwargs[p.name] = await value(ctx, hints.get(p.name, p.annotation), p.name)
    result = fn(**kwargs)
    if inspect.isawaitable(result):
        result = await asyncio.wait_for(result, 2.5)
    if inspect.isasyncgen(result):
        rows = []
        try:
            async with asyncio.timeout(2.5):
                async for item in result:
                    rows.append(item)
                    if len(rows) >= 8:
                        break
        finally:
            await result.aclose()
        return f"iterador, {len(rows)} elementos"
    if isinstance(result, Response):
        if result.getStream() is not None:
            async with asyncio.timeout(8):
                chunks = [c async for c in result.getStream()]
            data = b"".join(chunks)
        else:
            data = result.getBody() or b""
        await result.runBackground()
        return f"HTTP {result.getStatusCode()}, {len(data)} bytes"
    if isinstance(result, dict):
        return "diccionario con " + ", ".join(sorted(str(k) for k in result)[:5])
    from orionis.mcp import McpResponse

    if isinstance(result, McpResponse):
        content = (
            ", ".join(type(item).__name__ for item in result.content) or "sin bloques"
        )
        return f"McpResponse, rol {result.role}, contenido {content}, is_error={result.is_error}"
    if result is None:
        return "None"
    if isinstance(result, (str, int, bool, float)):
        return type(result).__name__ + " " + str(result)[:45]
    return type(result).__name__


def brief(exc):
    from web import reason

    return reason(exc)


async def exercise(examples, block, module, router):
    from types import SimpleNamespace
    from orionis.mcp import Server
    from orionis.mcp.server.compiler import compile_server
    from orionis.realtime import Hub, HubContext, HubClients, HubGroups
    from orionis.realtime.connection import RealtimeConnection
    from orionis.realtime.protocol import HubProtocol, Completion
    from jinja2 import Environment
    from jinja2.ext import Extension
    from orionis.realtime.contracts.manager import IConnectionManager
    from orionis.realtime.metadata import compile_hub
    from tests.http.test_websocket import _ASGIPeer
    from orionis.support.facades import Mcp
    from orionis.support.entities.base import BaseEntity

    tree = ast.parse(block.code)
    from web_flujos import module_result

    observed = await module_result(block, module)
    if observed is not None:
        return observed
    checks = []
    missing = []
    declarations = 0
    called = 0
    if "Route." in block.code:
        exported = router.export()
        paths = [
            str(x["method"]) + " " + str(x["path"])
            for x in exported["routes"]
            if x["path"]
            not in {
                "/favicon.ico",
                examples.app.routeHealthCheck,
                "/robots.txt",
                "/sitemap.xml",
            }
        ]
        if paths:
            checks.append(
                f"Router.export() contiene {len(paths)} registros: "
                + ", ".join(paths[:6])
            )
            declarations += 1
        elif "Route.fallback" in block.code and exported["fallback"]:
            checks.append("Router.export incluyó fallback")
            declarations += 1
    if "Mcp.web(" in block.code or "Mcp.local(" in block.code:
        items = Mcp.servers()
        assert items
        checks.append(
            "Mcp.servers() contiene "
            + ", ".join(
                f"{transport} {address}: {kind.__name__}"
                for transport, address, kind in items
            )
        )
        declarations += 1
    if re.search(r"\bapp\.with(?:Providers|Routing|Middleware|Config)", block.code):
        assert module.app is not examples.app
        changes = [
            attr.attr
            for attr in ast.walk(tree)
            if isinstance(attr, ast.Attribute) and attr.attr.startswith("with")
        ]
        checks.append(
            "El constructor de una aplicación nueva aceptó antes de create() la configuración "
            + ", ".join(changes)
            + "."
        )
        declarations += 1
    from orionis.http.adapters.websocket.asgi import ASGIWebSocketTransport

    peer = _ASGIPeer("/ws/lobby")
    sock = WebSocket(
        ASGIWebSocketTransport(peer.scope, peer.receive, peer.send),
        ASGITransportAdapter(peer.scope),
        params={"room": "lobby", "project_id": 7, "channel": "audit"},
    )
    await peer.events.put(
        {
            "type": "websocket.receive",
            "text": '{"text":"Sample","message":"Sample","name":"Ada"}',
        }
    )
    await peer.events.put({"type": "websocket.disconnect", "code": 1000})
    ctx = SimpleNamespace(
        app=examples.app,
        owner=examples.owner,
        member=examples.member,
        request=build_request(block),
        session=Session(),
        socket=sock,
        hub_context=HubContext(connection_id="demo", socket=sock),
    )
    ctx.request.state.session = ctx.session
    async with examples.app.beginScope() as scope:
        scope[Request] = ctx.request
        scope[ISession] = ctx.session
        scope[WebSocket] = sock
        if "/authentication" in block.page:
            from orionis.auth import AuthenticationContext
            from orionis.auth.context import bind_auth_context
            from orionis.auth.contracts import IPermissionRepository

            bind_auth_context(
                AuthenticationContext(
                    identity=ctx.owner,
                    guard="session",
                    repository=await ctx.app.make(IPermissionRepository),
                )
            )
        if (
            block.page.endswith("authentication/account-recovery")
            and block.ordinal == 2
        ):
            from web_flujos import recovery

            return await recovery(block, module, ctx)
        if block.page.endswith(
            "validation/constraints-and-reference"
        ) and block.ordinal in (27, 31, 36, 46, 51, 56, 58):
            from web_flujos import constraints

            return await constraints(block, module)
        if "Mcp.resourceUpdated(" in block.code:
            for imported in vars(module).values():
                if (
                    inspect.isclass(imported)
                    and issubclass(imported, Server)
                    and imported is not Server
                ):
                    Mcp.local("sample", imported)
                    break
        if (
            "localized" in block.code or "reports.index" in block.code
        ) and "Route." not in block.code:
            from orionis.support.facades import Route

            def report_fixture():
                return "Report"

            Route.get("/reports", report_fixture).name("reports.index")
            Route.get("/reports/{language:str}", report_fixture).name(
                "localized.reports"
            )
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name.startswith("_"):
                    continue
                if node.name == "main" and any(
                    isinstance(item, ast.Expr)
                    and ast.unparse(item) == "asyncio.run(main())"
                    for item in tree.body
                ):
                    checks.append("main() finalizó al ejecutar el bloque")
                    called += 1
                    continue
                if node.name == "encode_product_code":
                    assert (
                        module.encode_product_code(module.ProductCode("P-007"))
                        == "P-007"
                    )
                    checks.append(
                        "El codificador transformó ProductCode('P-007') en P-007"
                    )
                    called += 1
                    continue
                try:
                    text = await call(getattr(module, node.name), ctx)
                    checks.append(f"{node.name} → {text}")
                    called += 1
                except Exception as exc:
                    missing.append(node.name + " (" + brief(exc) + ")")
            if not isinstance(node, ast.ClassDef):
                continue
            kind = getattr(module, node.name)
            if issubclass(kind, Extension):
                environment = Environment(extensions=[kind])
                rendered = environment.from_string("{% support_link %}").render()
                assert "<a" in rendered and "href=" in rendered
                checks.append("Jinja compiló la etiqueta y renderizó su enlace")
                called += 1
                continue
            if issubclass(kind, Schema):
                fields = msgspec.structs.fields(kind)
                declared = {
                    item.target.id
                    for item in node.body
                    if isinstance(item, ast.AnnAssign)
                    and isinstance(item.target, ast.Name)
                    and not item.target.id.startswith("_")
                }
                assert declared.issubset({f.name for f in fields} | set(vars(kind)))
                checks.append(
                    f"{node.name}: campos " + ", ".join(f.encode_name for f in fields)
                )
                declarations += 1
                continue
            if issubclass(kind, Server):
                catalog = compile_server(kind)
                checks.append(
                    f"{node.name}: catálogo compilado con {len(catalog.tools)} herramientas, {len(catalog.resources)} recursos fijos, {len(catalog.templates)} plantillas de URI y {len(catalog.prompts)} prompts"
                )
                declarations += 1
                continue
            if issubclass(kind, TestCase):
                missing.append(
                    node.name
                    + " requiere ejecutar sus casos mediante el runner de Orionis"
                )
                continue
            members = [
                item.name
                for item in node.body
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                and (not item.name.startswith("_") or item.name == "__call__")
            ]
            if not members:
                if issubclass(kind, BaseEntity):
                    obj = kind()
                    checks.append(
                        node.name + " construida y validada con su configuración"
                    )
                else:
                    info = [x.id for x in node.bases if isinstance(x, ast.Name)]
                    assert issubclass(kind, object)
                    for assignment in node.body:
                        if not isinstance(assignment, ast.Assign) or not isinstance(
                            assignment.targets[0], ast.Name
                        ):
                            continue
                        try:
                            expected = ast.literal_eval(assignment.value)
                        except (ValueError, TypeError):
                            continue
                        assert getattr(kind, assignment.targets[0].id) == expected
                    keys = [k for k in vars(kind) if not k.startswith("_")]
                    checks.append(
                        f"{kind.__name__}: bases {', '.join(info) or 'object'}, atributos {', '.join(keys[:6]) or 'heredados'}"
                    )
                declarations += 1
                continue
            try:
                obj = await examples.app.build(kind)
                if issubclass(kind, Hub):
                    methods = compile_hub(kind)
                    checks.append("Hub compilado: " + ", ".join(methods))
                    declarations += 1
                    manager = await examples.app.make(IConnectionManager)
                    obj.context = ctx.hub_context
                    obj.clients = HubClients(manager, kind, caller_id="demo")
                    obj.groups = HubGroups(manager, "demo")
                    if not ctx.socket.accepted:
                        await ctx.socket.accept()
                    conn = RealtimeConnection(
                        ctx.hub_context, kind, HubProtocol("json"), manager.config
                    )
                    manager.register(conn)
                    conn.ready = True
            except Exception as exc:
                missing.append(kind.__name__ + " (" + brief(exc) + ")")
                continue
            for name in members:
                method = getattr(obj, name)
                try:
                    if node.name == "HttpErrorDemoController":
                        try:
                            await call(method, ctx)
                        except ValueError as exc:
                            assert "invalid" in str(exc)
                            detail = "ValueError de conversión previsto por la guía"
                        else:
                            raise AssertionError("Falta el ValueError documentado")
                    elif node.name == "ConfirmationHub" and name == "ask":
                        task = asyncio.create_task(call(method, ctx))
                        async with asyncio.timeout(2):
                            while not any(
                                '"invoke"' in f.get("text", "") for f in peer.sent
                            ):
                                await asyncio.sleep(0)
                            frame = json.loads(peer.sent[-1]["text"])
                            assert frame["target"] == "confirmAction"
                            conn.complete(Completion(id=frame["id"], result=True))
                            detail = await task
                            assert detail == "bool True"
                    else:
                        detail = await call(method, ctx)
                    checks.append(f"{node.name}.{name} → {detail}")
                    called += 1
                except Exception as exc:
                    missing.append(node.name + "." + name + " (" + brief(exc) + ")")
            if issubclass(kind, Hub):
                await conn.cleanup()
                manager.unregister(conn)
    if peer.sent:
        checks.append(
            "eventos del peer ASGI: " + ", ".join(x["type"] for x in peer.sent[:4])
        )
    if missing:
        return block.result(
            "parcial",
            "; ".join(checks)
            or "Se ejecutó la definición del bloque con los imports resueltos.",
            "Falta completar " + "; ".join(missing),
        )
    if not checks:
        assignments = [
            n
            for n in tree.body
            if isinstance(n, (ast.Assign, ast.AnnAssign, ast.ImportFrom, ast.Import))
        ]
        names = [
            a.asname or a.name.partition(".")[0]
            for n in assignments
            if isinstance(n, (ast.ImportFrom, ast.Import))
            for a in n.names
        ]
        assert all(hasattr(module, n) for n in names)
        checks.append(
            "Se ejecutaron las instrucciones de nivel de módulo y se resolvieron "
            + str(len(names))
            + " nombres importados."
        )
        if any(
            isinstance(
                n, (ast.Assign, ast.AnnAssign, ast.Expr, ast.For, ast.With, ast.Assert)
            )
            for n in tree.body
        ):
            called += 1
    return block.result("ejecutado" if called else "declaración", "; ".join(checks))
