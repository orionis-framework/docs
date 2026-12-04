"""Local project and bounded inputs for service examples of Orionis 1.10.3."""

import ast
import asyncio
from copy import copy
from pathlib import Path
import inspect
import os
import shutil
import socket
import sys
from typing import Annotated, get_args, get_origin
from uuid import UUID, uuid4

from comun import backlog, page_blocks
from repetir import historical

SECTIONS = set(
    "queues mail storage cache http-client logging cryptography exceptions getting-started contribute deployment".split()
)
CATALOG = "https://catalog.example.com"


def prepare(root, source, page):
    namespace = {}
    exec(historical("app_environment"), namespace)
    clean = namespace["app_environment"]()
    os.environ.clear()
    os.environ.update(clean)
    os.environ.update(
        APP_KEY=os.urandom(16).hex(),
        APP_CIPHER="AES-256-GCM",
        DB_CONNECTION="sqlite",
        DB_DATABASE=str(root / "local.sqlite"),
        QUEUE_CONNECTION="sync",
        CACHE_STORE="file",
        CACHE_FILE_PATH=str(root / "cache"),
        FILESYSTEM_DISK="local",
        LOCAL_PATH=str(root / "private"),
        PUBLIC_PATH=str(root / "public"),
        MAIL_MAILER="file",
        MAIL_FROM_ADDRESS="guide@example.com",
        MAIL_FILE_PATH=str(root / "storage/mail"),
    )
    os.chdir(root)
    sys.path.insert(0, str(root))
    for name in ("app", "bootstrap", "resources", "routes", "database"):
        if (source / name).is_dir():
            shutil.copytree(
                source / name, root / name, ignore=shutil.ignore_patterns("__pycache__")
            )

    def only_local(self, address):
        host = address[0] if isinstance(address, tuple) else address
        if host not in {"127.0.0.1", "::1", "localhost"}:
            raise OSError("La prueba solo permite conexiones locales")
        return original(self, address)

    original = socket.socket.connect
    socket.socket.connect = only_local
    locale = page.split("/")[0]
    group = [b for b in backlog(SECTIONS) if b.page.startswith(locale + "/")]
    local = list(page_blocks(page))
    # Page-local examples take precedence over same-named examples in other recipes.
    blocks = local + [b for b in group if b.page != page]
    declarations = {}
    imports = {}
    for block in blocks:
        for node in ast.parse(block.code).body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                declarations.setdefault(node.name, block)
            if isinstance(node, ast.ImportFrom) and (node.module or "").startswith(
                "app."
            ):
                imports.setdefault(node.module, []).extend(a.name for a in node.names)
    for module, names in imports.items():
        target = root.joinpath(*module.split(".")).with_suffix(".py")
        if target.exists() and module != "app.exceptions.handler":
            continue
        matches = [declarations[n] for n in names if n in declarations]
        if not matches:
            continue
        chosen = next(
            (b for b in matches if "class OrderConflict" in b.code), matches[0]
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(chosen.code, encoding="utf-8")
    for path in (
        "resources/views/emails/welcome.html",
        "resources/views/emails/welcome.txt",
    ):
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("Welcome, {{ name }}.", encoding="utf-8")
    for filename in ("users", "products", "orders"):
        path = root / "routes/v1" / (filename + ".py")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    (root / "bootstrap/app.py").write_text(
        "from pathlib import Path\nfrom orionis import Application\n"
        "from orionis.foundation.config.http_client import HttpClientProfile\n"
        "app = Application(base_path=Path.cwd()).withRouting(console=[])\n"
        f"app.withConfigHttpClient(allowed_origins=[{CATALOG!r}],clients={{'catalog':HttpClientProfile(base_url={CATALOG!r})}})\n"
        + (
            "from app.exceptions.handler import ExceptionHandler\napp.withExceptionHandler(ExceptionHandler)\n"
            if page.endswith("/exceptions/handling-exceptions")
            else ""
        )
        + (
            "from orionis.foundation.config.filesystems import Disks, S3\n"
            "app.withConfigFilesystems(disks=Disks(s3=S3(key='fixture',secret='fixture-only',"
            "bucket='audit-bucket',region='us-east-1',endpoint='http://127.0.0.1:9',use_path_style_endpoint=True)))\n"
            if page.endswith("/storage/files-and-directories")
            else ""
        )
        + (
            ""
            if page.endswith(
                (
                    "/http-client/configuration",
                    "/getting-started/architecture-and-lifecycle",
                )
            )
            else "app.create()\n"
        ),
        encoding="utf-8",
    )


async def seed(app):
    from orionis.support.facades import Queue, Storage

    await app.boot()
    manager = await Queue.resolve()
    await manager.migrate()
    import sqlite3

    with sqlite3.connect(os.environ["DB_DATABASE"]) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, body TEXT)"
        )
        conn.execute("INSERT INTO notes(body) VALUES ('Example')")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, "
            "password TEXT, active BOOLEAN, email_verified_at TEXT, remember_token TEXT, created_at TEXT, updated_at TEXT)"
        )
    disk = Storage.disk("local")
    for key in (
        "reports/42.txt",
        "reports/daily.csv",
        "reports/monthly.csv",
        "reports/latest.csv",
        "reports/summary.txt",
        "reports/42.csv",
        "drafts/42.txt",
        "documents/42.pdf",
        "reports/annual.csv",
        "reports/annual.txt",
        "reports/stock.csv",
        "reports/example.txt",
        "drafts/annual.txt",
    ):
        await disk.put(key, b"id,total\n42,12\n")


def http_fixtures(http, tree):
    urls = {
        "/products",
        "/products/42",
        "/products/43",
        "/products/42/stock",
        "/products/42/label",
        "/exports",
        "/products?page=2&sort=name",
        "/products?page=2&tag=home+office&tag=caf%C3%A9",
        "/products?page=2&tag=home%20office&tag=caf%C3%A9",
    }
    urls.update(
        n.value
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant)
        and isinstance(n.value, str)
        and n.value.startswith("/")
        and "{" not in n.value
    )
    data = dict(id=42, name="Notebook", tags=["paper"], owner=None)
    fixtures = {}
    for url in urls:
        payload = dict(data=data, stock=8, id=42, next_cursor=None, items=[data])
        if url == "/products":
            payload["data"] = [data]
        if url == "/exports":
            payload["id"] = "export-42"
        for method in ("GET", "HEAD", "OPTIONS", "POST", "PUT", "PATCH", "DELETE"):
            body = copy(payload)
            if url == "/products" and method == "POST":
                body["data"] = data
            target = CATALOG + url
            fixtures[method, target] = http.response(
                body, status=201 if method == "POST" else 200
            )
            if method == "GET" and url.endswith("/label"):
                fixtures[method, target] = http.response(
                    b"%PDF-1.4\n", headers={"Content-Type": "application/pdf"}
                )
    return fixtures


async def get_value(p, ns, app):
    ann = p.annotation
    if isinstance(ann, str):
        try:
            ann = eval(ann, ns)
        except (NameError, TypeError):
            pass
    if get_origin(ann) is Annotated:
        ann = get_args(ann)[0]
    args = get_args(ann)
    if type(None) in args:
        ann = next(a for a in args if a is not type(None))
    key = p.name
    name = getattr(ann, "__name__", str(ann))
    from servicios_colas import queue_value

    handled, value = await queue_value(p, name, app)
    if handled:
        return value
    if key == "app" or name == "IApplication":
        return app
    if name == "IDefaultResponses":
        from orionis.http.default.responses import DefaultResponses

        return await app.build(DefaultResponses)
    if name == "MailResult":
        from orionis.support.facades import Mail

        return (
            await Mail.mailer("file")
            .to("audit@example.com")
            .subject("Fixture")
            .raw("Local")
        )
    if key == "factory" and name == "TransportFactory":
        from orionis.mail.transports.file import FileTransport

        return lambda *a, **kw: FileTransport(Path.cwd() / "storage/mail")
    if key == "load_subject":

        async def subject():
            return "Example subject"

        return subject
    if key == "config" and name == "Mapping":
        return {"path": str(Path.cwd() / "storage/archive-mail")}
    if key == "token" and "EncryptedPayload" in ns and "PlaintextPayload" in ns:
        from orionis.support.facades import Crypt

        return Crypt.encrypt("example")
    if key in {"exception", "error"}:
        return ns.get("OrderConflict", ValueError)("example")
    if key == "request":
        from orionis.http import Request
        from orionis.http.adapters.request.asgi import ASGITransportAdapter
        from orionis.http.enums.interfaces import Interface

        scope = {
            "type": "http",
            "method": "GET",
            "headers": [],
            "scheme": "http",
            "path": "/audit",
            "query_string": b"",
            "server": ("localhost", 80),
            "client": ("127.0.0.1", 3123),
            "http_version": "1.1",
        }
        from orionis.http.payload.body import BodyStream

        payload = (
            b'--audit\r\nContent-Disposition: form-data; name="document"; filename="sample.txt"\r\n'
            b"Content-Type: text/plain\r\n\r\nsample\r\n--audit--\r\n"
        )
        scope["headers"] = [
            (b"content-type", b"multipart/form-data; boundary=audit"),
            (b"content-length", str(len(payload)).encode()),
        ]

        async def receive():
            return {"type": "http.request", "body": payload, "more_body": False}

        return Request(
            interface=Interface.ASGI,
            adapter=ASGITransportAdapter(scope),
            body_stream=BodyStream(
                interface=Interface.ASGI, receive_or_protocol=receive
            ),
        )
    if key in {"load_report", "lookup", "resolver"}:

        async def resolve(*args):
            return {"id": 42, "total": 12}

        return resolve
    if name == "UploadedFile":
        source = ann("document.txt", "text/plain")
        source.write(b"example")
        return source
    if key in {"stop", "stop_event", "shutdown"}:
        value = asyncio.Event()
        value.set()
        return value
    if key in {"stored_hash", "argon2_hash", "bcrypt_hash", "stored_bcrypt_hash"}:
        from orionis.support.facades import Hash

        hashing = await Hash.resolve()
        return await hashing.driver("bcrypt" if "bcrypt" in key else "argon2").make(
            "example-password"
        )
    if name == "UUID":
        return UUID(int=42)
    if key in {"chunks", "stream", "source_chunks"}:

        async def chunks():
            yield b"example\n"

        return chunks()
    if name == "Path":
        value = Path.cwd() / "sample.pdf"
        value.write_bytes(b"%PDF-1.4\n")
        return value
    if ann is bool:
        return True
    if ann is int:
        return 42
    if ann is float:
        return 4.25
    if ann is bytes:
        return b"example"
    if ann is str or key in {"raw_value", "recipient"}:
        return {
            "name": "Ana",
            "email": f"ana-{uuid4().hex[:8]}@example.com",
            "recipient": "ana@example.com",
            "address": "ana@example.com",
            "source_disk": "local",
            "target_disk": "public",
            "disk_name": "public",
            "raw_value": "42",
            "password": "example-password",
            "candidate": "example-password",
            "username": "audit",
            "mode": "rb",
        }.get(key, "example")
    if get_origin(ann) is list or ann is list:
        return (
            [42, 43]
            if key == "ids"
            else ["one", "two"]
            if key == "features"
            else [{"id": 42}]
        )
    if get_origin(ann) is tuple:
        return ("one", "two")
    if get_origin(ann) is dict or ann is dict:
        return {"id": 42, "total": 12}
    if name.startswith("I") and inspect.isclass(ann):
        return await app.make(ann)
    if name == "FailureContext":
        return ann(flow="http", operation="audit")
    if inspect.isclass(ann) and ann not in {object, inspect.Parameter.empty}:
        return await construct(ann, ns, app)
    if key == "value":
        return 42
    raise LookupError("Falta una entrada para " + key + " (" + name + ")")


async def kwargs(fn, ns, app):
    from annotationlib import Format

    try:
        params = inspect.signature(fn).parameters.values()
    except (TypeError, NameError):
        params = inspect.signature(
            fn, annotation_format=Format.STRING
        ).parameters.values()
    return {
        p.name: await get_value(p, ns, app)
        for p in params
        if p.name not in {"cls", "self"}
        and p.kind not in {p.VAR_POSITIONAL, p.VAR_KEYWORD}
        and p.default is p.empty
    }


async def construct(cls, ns, app):
    from unittest import TestCase

    if issubclass(cls, TestCase):
        return cls()
    return cls(**await kwargs(cls, ns, app))
