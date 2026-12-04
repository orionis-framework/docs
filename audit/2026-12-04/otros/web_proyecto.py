"""Instala los ejemplos locales del manual como módulos y plantillas en un proyecto efímero."""

from pathlib import Path
import re
import sys
import subprocess

from comun_otros import AUDIT, seleccionar
from comun import page_blocks as pyblocks
from web_asgi import write_file, views, routes_from


def slug(b):
    return b.page.split("/", 1)[1]


def template_name(b):
    return "audit/" + slug(b).replace("/", "_") + "_" + str(b.ordinal)


def prepare(locale):
    sys.path.insert(0, str(AUDIT / "previos"))
    from datos_validacion import prepare_validation, png
    from lote import bloques
    from orionis import __file__ as package

    root = Path(package).resolve().parents[1]
    blocks = [b for b in seleccionar("web") if b.page.startswith(locale + "/")]
    views(locale)

    prepare_validation(
        locale, [b for b in bloques({"validation"}) if b.page.startswith(locale + "/")]
    )
    api = ["routes/constraints.py"]

    def install(page, n, path):
        write_file(path, pyblocks(locale + "/" + page)[n - 1].code)

    def route(page, n, path):
        install(page, n, path)
        api.append(path)

    for suffix in ("requests", "responses"):
        for pb in pyblocks(locale + "/http/" + suffix):
            if routes_from(pb):
                path = f"routes/{suffix}_{pb.ordinal}.py"
                write_file(path, pb.code)
                api.append(path)
    files = {
        "authentication/policies": {
            1: "app/policies/user_policy.py",
            2: "app/providers/authorization_provider.py",
            4: "app/http/controllers/member_controller.py",
            5: "routes/member.py",
        },
        "authentication/personal-access-tokens": {
            3: "app/http/controllers/token_report_controller.py",
            4: "routes/token.py",
        },
        "http/exceptions": {
            1: "app/http/controllers/http_error_demo_controller.py",
            2: "routes/demo_errors.py",
        },
        "realtime/routing-and-lifecycle": {
            1: "app/http/controllers/live_demo_controller.py",
            2: "app/realtime/status_hub.py",
            3: "routes/live_ws.py",
            4: "routes/live_events.py",
        },
        "realtime/streaming-and-sse": {
            5: "app/http/controllers/report_progress_controller.py",
            6: "routes/reports_progress.py",
            10: "app/http/controllers/report_export_controller.py",
            11: "routes/export.py",
        },
        "realtime/chat": {1: "app/realtime/hubs/chat_hub.py", 2: "routes/chat.py"},
        "realtime/hubs-and-methods": {
            1: "app/realtime/echo.py",
            3: "app/realtime/math.py",
            5: "app/realtime/search.py",
            6: "app/realtime/profile.py",
            7: "app/services/message_formatter.py",
            8: "app/realtime/preview.py",
        },
        "realtime/protocol-and-streaming": {
            1: "app/realtime/feed.py",
            3: "app/realtime/confirmation.py",
        },
        "realtime/websocket": {
            2: "app/realtime/socket.py",
            4: "app/services/socket_dependencies.py",
            5: "app/realtime/dependency_socket.py",
            9: "app/http/schemas/socket_message.py",
            10: "app/realtime/message_socket.py",
        },
        "validation/controllers-and-http": {
            1: "app/http/schemas/create_user_schema.py",
            2: "app/http/schemas/user_preview_schema.py",
            3: "app/http/controllers/preview_user_controller.py",
            4: "routes/preview_user.py",
            5: "app/http/controllers/quantity_preview_controller.py",
            6: "routes/quantity.py",
        },
        "validation/validation-and-errors": {
            2: "app/http/controllers/preview_order_controller.py",
            3: "routes/orders.py",
            5: "app/http/controllers/preview_contacts_controller.py",
            6: "routes/contacts.py",
        },
        "validation/application-rules": {
            2: "app/http/controllers/preview_batch_controller.py",
            3: "routes/batch.py",
            4: "app/http/controllers/check_server_controller.py",
            5: "routes/server.py",
        },
        "validation/declaring-schemas": {
            20: "app/http/controllers/typed_values_controller.py",
            21: "routes/typed.py",
        },
        "mcp/prompts": {
            2: "app/mcp/prompts/greeting_prompt.py",
            4: "app/mcp/servers/greeting_server.py",
        },
        "mcp/servers-and-routes": {
            2: "app/mcp/servers/demo_server.py",
            3: "routes/ai.py",
        },
        "mcp/advanced-workflows": {
            1: "app/mcp/progress.py",
            2: "app/mcp/export.py",
            3: "app/mcp/status.py",
            5: "app/mcp/catalog.py",
            6: "app/mcp/echo.py",
        },
        "mcp/testing": {1: "tests/integration/test_greeting_mcp.py"},
    }
    websocket = ["routes/live_ws.py", "routes/chat.py", "routes/additional_ws.py"]
    for page, items in files.items():
        for n, path in items.items():
            install(page, n, path)
            if (
                path.startswith("routes/")
                and path not in websocket
                and path != "routes/ai.py"
            ):
                api.append(path)
    ws = ["from orionis.support.facades import Route"]
    for name, klass in (
        ("echo", "ChatHub"),
        ("math", "MathHub"),
        ("profile", "ProfileHub"),
        ("search", "SearchHub"),
        ("preview", "PreviewHub"),
        ("feed", "FeedHub"),
        ("confirmation", "ConfirmationHub"),
    ):
        ws.extend(
            [
                f"from app.realtime.{name} import {klass}",
                f"Route.hub('/realtime/{name}',{klass})",
            ]
        )
    for name, klass, path in (
        ("socket", "ChatSocket", "/ws/chat"),
        (
            "dependency_socket",
            "DependencySocketController",
            "/ws/dependencies/{room:slug}",
        ),
        ("message_socket", "MessageSocketController", "/ws/rooms/{room:slug}"),
    ):
        ws.extend(
            [
                f"from app.realtime.{name} import {klass}",
                f"Route.websocket({path!r},{klass})",
            ]
        )
    write_file("routes/additional_ws.py", "\n".join(ws))
    ai = Path("routes/ai.py").read_text("utf8")
    for name, klass in (
        ("progress", "ReportsServer"),
        ("export", "ExportServer"),
        ("status", "StatusServer"),
        ("catalog", "CatalogServer"),
        ("echo", "ExtendedServer"),
    ):
        ai += f"\nfrom app.mcp.{name} import {klass}\nMcp.web('/mcp/{name}',{klass})\n"
    ai += "\nfrom app.mcp.servers.greeting_server import GreetingServer\nMcp.web('/mcp/prompt',GreetingServer)\n"
    write_file("routes/ai.py", ai)
    install(
        "authentication/account-recovery",
        2,
        "app/http/controllers/account_recovery_controller.py",
    )
    install("authentication/account-recovery", 3, "routes/recovery_api.py")
    global_messages = next(
        b for b in blocks if slug(b) == "views/globals" and b.lang == "json"
    )
    write_file("resources/lang/en/messages.json", global_messages.code)
    for b in blocks:
        if b.lang not in {"html", "jinja"}:
            continue
        body = b.code
        write_file("resources/views/" + template_name(b) + ".html", body)
        intro = b.before.rsplit("\x60\x60\x60", 1)[-1]
        paths = re.findall(r"resources/views/([\w./-]+\.html)", intro)
        if paths:
            write_file("resources/views/" + paths[-1], body)
    for path, data in {
        "avatar.png": png(800, 800),
        "square-800.png": png(800, 800),
        "wide-800x400.png": png(800, 400),
        "notes.txt": b"sample notes",
        "document.pdf": b"%PDF-1.7",
    }.items():
        Path(path).write_bytes(data)
    for p in root.glob("reactor"):
        Path("reactor").write_bytes(p.read_bytes())
    write_file(
        "routes/checks.py",
        "from web_plantillas import render_example\nfrom orionis.support.facades import Route\nRoute.get('/docs/template/{section:str}/{number:int}',render_example)\ndef product42(): return {'data':{'name':'Notebook'}}\nRoute.get('/products/42',product42)\ndef show_report(report_id:int): return {'id':report_id}\nRoute.get('/lookup/{report_id:int}', show_report).name('reports.show')\n",
    )
    api.remove("routes/reports_progress.py")
    web = [
        "routes/reports_progress.py",
        "routes/recovery.py",
        "routes/recovery_api.py",
        "routes/locales.py",
        "routes/view_helpers.py",
        "routes/reports.py",
        "routes/checks.py",
    ]
    with Path("routes/checks.py").open("a", encoding="utf8") as checks:
        checks.write(
            "from orionis.auth.middleware import AuthenticateTokenMiddleware\nRoute.get('/docs/private/{section:str}/{number:int}',render_example).middleware(AuthenticateTokenMiddleware)\n"
        )
        checks.write(
            "from orionis.http import response\nfrom pathlib import Path\ndef browser_host():return response.html(Path('browser-host.html').read_text('utf8'))\ndef browser_module():return response.make(Path('browser-example.mjs').read_bytes(),media_type='text/javascript',headers={'Content-Type':'text/javascript'})\nRoute.get('/__runner',browser_host)\nRoute.get('/__module.mjs',browser_module)\n"
        )
    write_file(
        "bootstrap/app.py",
        "from pathlib import Path\nfrom orionis import Application\n"
        + "from app.providers.view_helpers_provider import ViewHelpersProvider\nfrom app.providers.authorization_provider import AuthorizationProvider\n"
        + f"app=Application(base_path=Path.cwd()).withProviders(ViewHelpersProvider,AuthorizationProvider).withRouting(api={api!r},web={web!r},websocket={websocket!r},ai='routes/ai.py').create()\n",
    )
    subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            "import asyncio;from web_cuentas import seed;asyncio.run(seed())",
        ],
        check=True,
        capture_output=False,
    )
    return blocks
