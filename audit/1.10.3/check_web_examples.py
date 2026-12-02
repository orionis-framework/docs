"""Exercise the manual's web examples in an isolated Orionis 1.10.3 application."""

import argparse
import asyncio
import json
import os
import re
import sqlite3
import struct
import subprocess
import sys
import tempfile
import zlib
from contextlib import asynccontextmanager, closing
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

import httpx
from app_environment import app_environment

DOCS = Path(__file__).resolve().parents[2] / "src/content/docs"


def blocks(page: str, language: str = "python") -> list[str]:
    """Read fenced blocks of one language in their published order."""
    return re.findall(
        rf"^```{language}\n(.*?)^```[ \t]*$", page, re.DOTALL | re.MULTILINE
    )


def select(page: str, marker: str, language: str = "python") -> str:
    """Select the unique documented block containing the marker."""
    (result,) = [block for block in blocks(page, language) if marker in block]
    return result


def write(name: str, value: str) -> None:
    """Install one example file inside the temporary project."""
    path = Path(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def prepare(locale: str) -> dict[str, tuple[dict, dict]]:
    """Build routes from the examples and collect their expected payload pairs."""

    def read(slug: str) -> str:
        return (DOCS / locale / (slug + ".md")).read_text(encoding="utf-8")

    sessions = read("sessions")
    views = read("views")
    auth = read("authentication/middleware")
    outbound = read("http-client")
    write(
        "app/http/controllers/theme_controller.py",
        select(sessions, "class ThemeController"),
    )
    write(
        "app/http/controllers/welcome_page_controller.py",
        select(views, "class WelcomePageController"),
    )
    write(
        "app/http/controllers/access_examples_controller.py",
        select(auth, "class AccessExamplesController"),
    )
    write(
        "resources/views/preferences/theme.html",
        select(sessions, "{% csrf %}", "jinja"),
    )
    write("resources/views/pages/welcome.html", select(views, "<!doctype", "jinja"))
    write(
        "routes/web.py",
        "\n".join(
            (
                select(sessions, 'Route.post("/preferences/theme"'),
                select(views, 'Route.get("/welcome-page"'),
                select(auth, '"/account/profile"'),
                """from orionis.session.contracts.session import ISession
from orionis.support.facades import Session

async def session_scope(session: ISession) -> dict:
    return {"shared": session is Session.scopedInstance() is await Session.resolve()}

Route.get("/session-scope", session_scope)
""",
            )
        ),
    )
    write("config/http_client.py", select(outbound, "class BootstrapHttpClient"))
    write("app/services/catalog_lookup.py", select(outbound, "async def fetch_product"))
    write(
        "app/services/catalog_methods.py",
        "\n".join(blocks(read("http-client/requests"))),
    )
    write("tests/test_http_client.py", select(outbound, "class TestCatalog"))
    write("tests/test_mcp.py", select(read("mcp/testing"), "class TestGreetingServer"))
    write(
        "app/realtime/hubs/chat_hub.py", select(read("realtime/chat"), "class ChatHub")
    )
    write("routes/realtime.py", select(read("realtime/chat"), "Route.hub("))

    reference = read("validation/constraints-and-reference")
    shared_imports = select(reference, "from datetime import date, datetime")
    routes = [select(read("http"), "async def greeting")]
    cases = {}
    for section in re.split(r"^### ", reference, flags=re.MULTILINE)[1:]:
        name = section.splitlines()[0]
        payloads = blocks(section, "json")
        if len(payloads) != 2 and name not in (
            "File",
            "Image",
            "MimeTypes",
            "Dimensions",
        ):
            continue
        example = blocks(section)[0]
        controller = re.search(r"class (\w+Controller)\(BaseController\)", example)[1]
        filename = f"rule_{name.lower()}"
        write(f"app/http/controllers/{filename}.py", shared_imports + "\n" + example)
        url = f"/rules/{name}"
        routes.append(
            f"from app.http.controllers.{filename} import {controller}\n"
            f"Route.post({url!r}, {controller})\n"
        )
        if payloads:
            cases[url] = tuple(json.loads(payload) for payload in payloads)
    assert len(cases) == 45, f"Unexpected number of JSON rule examples: {len(cases)}"
    database = Path("database.sqlite").resolve()
    os.environ.update(DB_CONNECTION="sqlite", DB_DATABASE=str(database))
    with closing(sqlite3.connect(database)) as connection:
        connection.execute(
            "CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT UNIQUE)"
        )
        connection.execute(
            "INSERT INTO users(email) VALUES (?)", ("registered@example.com",)
        )
        connection.commit()
    write("routes/api.py", "\n".join(routes))
    write(
        "bootstrap/app.py",
        """from pathlib import Path
from orionis import Application

app = (
    Application(base_path=Path(__file__).resolve().parents[1])
    .withRouting(api="routes/api.py", web="routes/web.py", websocket="routes/realtime.py")
    .create()
)
""",
    )
    write(
        "reactor",
        """import sys
from orionis.aio import Loop
from bootstrap.app import app

sys.exit(Loop.run(app.handleCommand(sys.argv)))
""",
    )
    for target in Path.cwd().rglob("*.py"):
        for parent in target.resolve().parents:
            if parent == Path.cwd():
                break
            (parent / "__init__.py").touch()
    return cases


@asynccontextmanager
async def running_app(app):
    """Send startup and shutdown events around in-process ASGI requests."""
    incoming = asyncio.Queue()
    outgoing = asyncio.Queue()
    task = asyncio.create_task(app({"type": "lifespan"}, incoming.get, outgoing.put))
    try:
        await incoming.put({"type": "lifespan.startup"})
        started = await asyncio.wait_for(outgoing.get(), timeout=20)
        assert started["type"] == "lifespan.startup.complete", started
        try:
            yield
        finally:
            from orionis.database.contracts import IConnectionManager

            manager = await app.make(IConnectionManager)
            await manager.disconnect()
            await incoming.put({"type": "lifespan.shutdown"})
            stopped = await asyncio.wait_for(outgoing.get(), timeout=20)
            assert stopped["type"] == "lifespan.shutdown.complete", stopped
    finally:
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)


async def exercise(cases: dict[str, tuple[dict, dict]]) -> None:
    """Dispatch the documented HTTP examples through the ASGI application."""
    from bootstrap.app import app

    async with (
        running_app(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app),
            base_url="http://localhost",
        ) as client,
    ):
        hello = await client.get("/greetings/Ada")
        assert hello.status_code == 200 and hello.json() == {"message": "Hello, Ada"}
        view = await client.get("/welcome-page")
        assert view.status_code == 200 and "Welcome to Orionis" in view.text
        guest = await client.get(
            "/account/profile", headers={"Accept": "application/json"}
        )
        assert guest.status_code == 401, guest.status_code
        assert (await client.get("/session-scope")).json() == {"shared": True}
        preference = await client.get("/preferences/theme")
        field = re.search(
            r'<input type="hidden" name="([^"]+)" value="([^"]+)"', preference.text
        )
        assert field, (
            f"Theme form did not render its CSRF field (HTTP {preference.status_code})"
        )
        saved = await client.post(
            "/preferences/theme", data={field[1]: field[2], "theme": "dark"}
        )
        assert saved.status_code == 303
        first, second = (
            await client.get("/preferences/theme"),
            await client.get("/preferences/theme"),
        )
        assert "Theme saved." in first.text and "Theme saved." not in second.text
        assert re.search(r'value="dark"\s+selected', second.text)
        for path, (accepted, rejected) in cases.items():
            ok = await client.post(path, json=accepted)
            invalid = await client.post(path, json=rejected)
            assert (ok.status_code, invalid.status_code) == (200, 422), (
                path,
                ok.status_code,
                invalid.status_code,
            )
        await check_uploads(client)
        await check_chat(app)
        await check_methods()


async def check_methods() -> None:
    """Run the eight outbound methods and both branches of the generic sender."""
    from app.services import catalog_methods as catalog
    from orionis.support.facades import Http

    results = [{"id": 42, "name": "Notebook"}]
    listed = Http.response({"data": results})
    item = Http.response({"data": {"id": 42, "name": "Notebook", "stock": 12}})
    tag = Http.response(headers={"ETag": '"v3"'})
    allowed = Http.response(status=204, headers={"Allow": "GET, HEAD"})
    methods = [
        ("GET", "/products?page=2", listed, catalog.list_products, (), results),
        (
            "POST",
            "/products",
            Http.response({"data": {"id": 42}}, status=201),
            catalog.create_product,
            (),
            42,
        ),
        ("PUT", "/products/42", item, catalog.replace_product, (), "Notebook"),
        ("PATCH", "/products/42", item, catalog.update_stock, (), 12),
        (
            "DELETE",
            "/products/42",
            Http.response(status=204),
            catalog.delete_product,
            (),
            204,
        ),
        ("HEAD", "/products/42", tag, catalog.product_etag, (), '"v3"'),
        (
            "OPTIONS",
            "/products/42",
            allowed,
            catalog.product_capabilities,
            (),
            "GET, HEAD",
        ),
        ("QUERY", "/products?page=2", listed, catalog.search_products, (), results),
        ("GET", "/products/42", item, catalog.inspect_product, (), "Notebook"),
        ("HEAD", "/products/42", tag, catalog.inspect_product, (True,), '"v3"'),
    ]
    for method, path, response, handler, args, expected in methods:
        async with Http.fake(
            {(method, "https://catalog.example.com" + path): response}
        ) as fake:
            assert await handler(*args) == expected, method
            fake.assertSentCount(1)


def png(width: int, height: int) -> bytes:
    """Generate a grayscale PNG fixture with the advertised dimensions."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data))
        )

    header = struct.pack(">2I5B", width, height, 8, 0, 0, 0, 0)
    pixels = zlib.compress(bytes((width + 1) * height))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", pixels)
        + chunk(b"IEND", b"")
    )


async def check_uploads(client: httpx.AsyncClient) -> None:
    """Send the accepted and rejected multipart cases through their controllers."""
    square = ("square.png", png(800, 800), "image/png")
    samples = {
        "File": (
            ("document.pdf", b"%PDF-1.7", "application/pdf"),
            (None, "not-a-file"),
        ),
        "Image": (square, ("notes.txt", b"plain text", "image/png")),
        "MimeTypes": (square, ("square.png", square[1], "text/plain")),
        "Dimensions": (square, ("wide.png", png(800, 400), "image/png")),
    }
    for rule, (accepted, rejected) in samples.items():
        for upload, expected in ((accepted, 200), (rejected, 422)):
            result = await client.post("/rules/" + rule, files={"value": upload})
            assert result.status_code == expected, (
                rule,
                result.status_code,
                result.text,
            )


async def check_chat(app) -> None:
    """Join the documented hub and check one group event and its acknowledgement."""
    incoming = asyncio.Queue()
    outgoing = asyncio.Queue()
    scope = {
        "type": "websocket",
        "scheme": "ws",
        "asgi": {"version": "3.0", "spec_version": "2.5"},
        "path": "/realtime/chat/docs",
        "query_string": b"",
        "headers": [(b"host", b"localhost")],
        "client": ("127.0.0.1", 12345),
        "server": ("localhost", 80),
        "subprotocols": [],
    }
    task = asyncio.create_task(app(scope, incoming.get, outgoing.put))

    async def receive():
        return await asyncio.wait_for(outgoing.get(), timeout=5)

    try:
        await incoming.put({"type": "websocket.connect"})
        assert (await receive())["type"] == "websocket.accept"
        assert json.loads((await receive())["text"])["type"] == "ready"
        invoke = {
            "type": "invoke",
            "id": "doc-1",
            "target": "publish",
            "args": [{"author": "Ada", "text": "Hi"}],
        }
        await incoming.put({"type": "websocket.receive", "text": json.dumps(invoke)})
        frames = [json.loads((await receive())["text"]) for _ in range(2)]
        grouped = {frame["type"]: frame for frame in frames}
        assert grouped["completion"]["result"] == {"delivered": 1, "failed": 0}
        assert (
            grouped["send"]["target"] == "message"
            and grouped["send"]["args"][0]["room"] == "docs"
        )
    finally:
        await incoming.put({"type": "websocket.disconnect", "code": 1000})
        await asyncio.wait_for(task, timeout=10)


def main() -> None:
    """Run a fresh application for the selected translation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("locale", choices=("en", "es"))
    locale = parser.parse_args().locale
    assert version("orionis") == "1.10.3", version("orionis")
    original = Path.cwd()
    with (
        patch.dict(os.environ, app_environment(), clear=True),
        tempfile.TemporaryDirectory(prefix="orionis-doc-web-") as project,
    ):
        try:
            os.chdir(project)
            sys.path.insert(0, project)
            cases = prepare(locale)
            asyncio.run(exercise(cases))
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "reactor",
                    "test",
                    "--start-dir",
                    "tests",
                    "--no-panel",
                    "--verbosity",
                    "1",
                ],
                check=True,
                timeout=120,
            )
            print(
                f"{locale}: 49 accepted/rejected rule pairs, greeting, session/CSRF/flash, view, guest access and chat verified."
            )
        finally:
            os.chdir(original)
            sys.path.remove(project)


if __name__ == "__main__":
    main()
