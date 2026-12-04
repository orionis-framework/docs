"""Ejecutar las guías web con el tag instalado editable y un proyecto efímero por idioma."""

import argparse
import ast
import asyncio
from collections import Counter, defaultdict
from importlib import import_module
import inspect
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import ModuleType
from unittest.mock import patch

from comun import AUDIT, HERE, backlog, page_blocks, read, save
from repetir import check_origin

AREAS = set(
    "validation http realtime authentication mcp sessions localization views".split()
)


class Examples:
    def __init__(self, locale, app, loop):
        self.locale, self.app, self.loop = locale, app, loop
        self.blocks = [b for b in backlog(AREAS) if b.page.startswith(locale + "/")]
        self.candidates = defaultdict(list)
        self.prepared = {}
        self.active = set()
        for page in dict.fromkeys(b.page for b in self.blocks):
            for block in page_blocks(page):
                for node in ast.parse(block.code).body:
                    if isinstance(
                        node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
                    ):
                        self.candidates[node.name].append(block)

    def source(self, name, block, path):
        options = [
            other
            for other in self.candidates[name]
            if other != block and other not in self.active
        ]

        def priority(other):
            slug = other.page.split("/", 1)[1]
            cross = int(
                any(w in path for w in ("chat_hub", "greeting_server", "demo_server"))
                and slug in ("realtime/chat", "mcp/testing", "mcp/servers-and-routes")
            )
            return (
                int(other.page == block.page),
                int(slug.split("/")[0] == block.page.split("/")[1]),
                cross,
                int(other.ordinal < block.ordinal),
                -abs(other.ordinal - block.ordinal),
            )

        return sorted(options, key=priority, reverse=True)

    def supply(self, block, tree):
        for node in tree.body:
            if (
                not isinstance(node, ast.ImportFrom)
                or not node.module
                or not node.module.startswith(("app.", "bootstrap."))
            ):
                continue
            try:
                package = import_module(node.module)
            except (ImportError, ModuleNotFoundError):
                package = sys.modules.setdefault(node.module, ModuleType(node.module))
            for alias in node.names:
                if node.module == "bootstrap.app" and alias.name == "app":
                    package.app = self.app
                    continue
                if node.module in ("app.models.user",) and hasattr(package, alias.name):
                    continue
                candidates = self.source(alias.name, block, node.module)
                for other in candidates:
                    try:
                        example = self.load(other)
                        item = getattr(example, alias.name)
                    except (
                        AttributeError,
                        ImportError,
                        NameError,
                        RuntimeError,
                        TypeError,
                        ValueError,
                    ):
                        continue
                    setattr(package, alias.name, item)
                    break

    def load(self, block):
        if block in self.prepared:
            return self.prepared[block]
        if block in self.active:
            raise RuntimeError("Ciclo en la preparación de archivos de ejemplo")
        key = f"guia.{block.page.replace('/', '.')}.{block.ordinal}"
        module = ModuleType(key)
        sys.modules[key] = module
        self.active.add(block)
        try:
            tree = ast.parse(block.code)
            self.supply(block, tree)
            if (
                "validation/constraints-and-reference" in block.page
                and block.ordinal != 1
            ):
                prefix = page_blocks(block.page)[0]
                module.__dict__.update(
                    {
                        k: v
                        for k, v in vars(self.load(prefix)).items()
                        if not k.startswith("__")
                    }
                )
            # A few snippets are intentionally continuations of the preceding file.
            assigned = {
                n.name
                for n in tree.body
                if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            }
            imported = {
                a.asname or a.name
                for n in tree.body
                if isinstance(n, (ast.Import, ast.ImportFrom))
                for a in n.names
            }
            for name in (
                {
                    n.id
                    for n in ast.walk(tree)
                    if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
                }
                - imported
                - assigned
            ):
                near = [
                    o
                    for o in self.source(name, block, "")
                    if o.page == block.page and o.ordinal < block.ordinal
                ]
                if near:
                    module.__dict__[name] = getattr(self.load(near[0]), name)
            if block.code.strip().startswith("class DirectoryServer(Server):"):
                from orionis.mcp import Server

                module.__dict__.setdefault("Server", Server)
            if block.code.strip().startswith("Route.") and "from " not in block.code:
                from orionis.support.facades import Route

                module.__dict__.setdefault("Route", Route)
            if re.search(
                r"\bapp\.with(?:Providers|Routing|Middleware|Config)", block.code
            ):
                from orionis import Application

                isolated = type("PrepararApp" + block.sha[:12], (Application,), {})(
                    base_path=Path.cwd()
                )
                module.app = isolated
            module.__dict__.setdefault("app", self.app)
            code = compile(
                block.code,
                key,
                "exec",
                flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT,
                dont_inherit=True,
            )
            if "from urllib.request import Request, urlopen" in block.code:
                from web_casos import urllib_response

                with patch(
                    "urllib.request.urlopen",
                    lambda request: urllib_response(self, block, request),
                ):
                    task = eval(code, module.__dict__)
            else:
                task = eval(code, module.__dict__)
            if inspect.isawaitable(task):
                self.loop.run(task)
            self.prepared[block] = module
            return module
        finally:
            self.active.discard(block)

    def exercise(self, block):
        from orionis.http.routes.router import Router
        from orionis.support.facades import Route, Mcp
        from orionis.mcp import McpConfig
        from orionis.mcp.manager import McpManager
        from orionis.mcp.subscriptions.event_bus import InMemoryMcpEventBus
        from web_casos import exercise

        router = Router(self.app)
        manager = McpManager(self.app, router, McpConfig(), InMemoryMcpEventBus())
        with (
            patch.object(Route, "_pinned_instance", router),
            patch.object(Mcp, "_pinned_instance", manager),
        ):
            try:
                # Dependency preparation can visit this block earlier. Measure its
                # own top-level effects against the fresh router and MCP registry.
                self.prepared.pop(block, None)
                module = self.load(block)
            except Exception as exc:
                return block.result(
                    "bloqueado",
                    "Se intentó cargar el texto literal en una aplicación temporal.",
                    reason(exc),
                )
            try:
                return self.loop.run(exercise(self, block, module, router))
            except Exception as exc:
                return block.result(
                    "parcial",
                    "El bloque literal se cargó y se intentó ejecutar su ejemplo.",
                    reason(exc),
                )


def reason(exc):
    text = " ".join(str(exc).split()).replace(str(Path.cwd()), "<proyecto>")
    return (
        type(exc).__name__
        + ": "
        + (text[:245] or "la expectativa de la sonda no se cumplió")
    )


def fixture(locale, output):
    import orionis
    from orionis import Application
    from orionis.metadata import VERSION

    assert VERSION == "1.10.3"

    def local_io_only(event, arguments):
        if event == "socket.connect" and isinstance(arguments[1], tuple):
            # asyncio on Windows creates a local socketpair for the event loop.
            if any(
                frame.function in ("_fallback_socketpair", "socketpair")
                for frame in inspect.stack(context=0)
            ):
                return
            raise ConnectionError(
                "La sonda aislada requiere un transporte local en memoria"
            )

    sys.addaudithook(local_io_only)
    core = Path(orionis.__file__).resolve().parents[1]
    sys.path.insert(0, str(core))
    os.environ.update(
        DB_CONNECTION="sqlite",
        DB_DATABASE=str(Path.cwd() / "audit.sqlite"),
        SESSION_DRIVER="memory",
        MAIL_MAILER="file",
        MAIL_FROM_ADDRESS="docs@example.test",
        MAIL_FILE_PATH=str(Path.cwd() / "mail"),
    )
    app = Application(base_path=Path.cwd()).withConfigApp(
        key=secrets.token_bytes(32), cipher="AES-256-GCM"
    )
    app.create()
    with asyncio.Runner() as loop:
        loop.run(app.boot())
        try:
            examples = Examples(locale, app, loop)
            from web_casos import install

            install(examples)
            rows = [examples.exercise(b) for b in examples.blocks]
            save(output, rows)
            print(locale, dict(Counter(r["estado"] for r in rows)))
        finally:
            loop.run(app.aclose())


def main(repo, output):
    check_origin(repo)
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
    env["PYTHONUTF8"] = "1"
    rows = []
    with TemporaryDirectory(prefix="orionis-bloques-web-") as root:
        for locale in ("en", "es"):
            directory = Path(root) / locale
            directory.mkdir()
            result = directory / "resultado.tsv"
            subprocess.run(
                [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-B",
                    __file__,
                    "--locale",
                    locale,
                    "--output",
                    result,
                ],
                cwd=directory,
                env=env,
                check=True,
            )
            indexed = {
                (row["página"], int(row["ordinal"])): row for row in read(result)
            }
            asgi_dir = directory / "asgi"
            asgi_dir.mkdir()
            asgi_file = directory / "asgi.tsv"
            subprocess.run(
                [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-B",
                    HERE / "web_asgi.py",
                    locale,
                    asgi_file,
                ],
                cwd=asgi_dir,
                env=env,
                check=True,
            )
            for row in read(asgi_file):
                key = (row["página"], int(row["ordinal"]))
                assert indexed[key]["sha256_actual"] == row["sha256_actual"]
                indexed[key] = row
            # The archived test stages these exact blocks in its disposable project.
            # For routes that reject the guest before the controller, the separate
            # direct invocation retains its own scope and outcome.
            subprocess.run(
                [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-B",
                    AUDIT / "repetir.py",
                    repo,
                    "web",
                    locale,
                ],
                cwd=directory,
                env=env,
                check=True,
            )
            mapping = {
                ("http", 1): "GET /greetings/Ada devolvió 200 y el saludo Hello, Ada.",
                (
                    "sessions",
                    1,
                ): "El formulario emitió un campo CSRF, el POST respondió 303 y la preferencia dark persistió después de que el flash de confirmación caducara.",
                (
                    "sessions",
                    2,
                ): "Las dos rutas GET y POST registradas sirvieron el formulario, guardaron la preferencia dark y conservaron el flash una sola visita.",
                (
                    "views",
                    1,
                ): "La ruta del controlador renderizó la plantilla y devolvió 200 con Welcome to Orionis.",
                (
                    "views",
                    2,
                ): "GET /welcome-page llegó al controlador registrado y devolvió el HTML esperado.",
                (
                    "mcp/testing",
                    1,
                ): "Reactor ejecutó TestGreetingServer con el McpTestClient, su servidor y su herramienta; pasaron sus aserciones de protocolo.",
                (
                    "realtime/chat",
                    1,
                ): "Un peer ASGI abrió el Hub, recibió ready y llamó a publish. Se observaron la entrega al grupo, delivered=1, failed=0 y la finalización.",
                (
                    "realtime/chat",
                    2,
                ): "El peer conectó la ruta /realtime/chat/docs, invocó publish y recibió el evento y la finalización.",
            }
            for (slug, ordinal), evidence in mapping.items():
                block = page_blocks(locale + "/" + slug)[ordinal - 1]
                key = (block.page, ordinal)
                assert indexed[key]["sha256_actual"] == block.sha
                indexed[key] = block.result(
                    "ejecutado", "Prueba ASGI/MCP de repetir.py web. " + evidence
                )
            rows.extend(indexed.values())
    assert len(rows) == len(list(backlog(AREAS)))
    save(output, rows)
    print(len(rows), dict(Counter(r["estado"] for r in rows)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", nargs="?", type=Path)
    parser.add_argument(
        "--output", type=lambda x: Path(x).resolve(), default=HERE / "web.tsv"
    )
    parser.add_argument("--locale", choices=("en", "es"))
    args = parser.parse_args()
    if args.locale:
        fixture(args.locale, args.output)
    else:
        main(args.repo.resolve(), args.output)
