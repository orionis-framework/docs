"""Ejecutar los comandos documentados en un proyecto temporal o contra servicios de loopback."""

import asyncio
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import shlex
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from comun_otros import page_blocks
from comun import page_blocks as pyblocks
from web_proyecto import slug


def commands(code):
    return [
        shlex.split(line, posix=True)
        for line in code.replace("\\\n", " ").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]


def curl(b, cmd, origin):
    args = list(cmd[1:])
    address = next(x for x in args if x.startswith(("http://", "https://")))
    url = urlsplit(address)
    assert url.hostname == "localhost" and url.port == 8000
    page = slug(b)
    n = b.ordinal
    if page == "validation/constraints-and-reference":
        rule = b.heading if n != 1 else "GreaterThan"
        args[args.index(address)] = "http://localhost:8000/rules/" + rule
    if page == "mcp/http-and-clients":
        Path("discover.json").write_text(page_blocks(b.page)[0].code, "utf8")
    tokenfile = Path(
        "policy-token.txt"
        if page == "authentication/policies"
        else (
            "revoke-token.txt"
            if url.path.endswith("current-token")
            else "read-token.txt"
        )
    )
    for i, v in enumerate(args):
        if "YOUR_" in v and "Bearer" in v and tokenfile.exists():
            args[i] = "Authorization: Bearer " + tokenfile.read_text("utf8").strip()
    port = urlsplit(origin).port
    exe = shutil.which("curl.exe") or shutil.which("curl")
    proc = subprocess.run(
        [
            exe,
            "--noproxy",
            "*",
            "--silent",
            "--show-error",
            "--max-time",
            "50",
            "--connect-to",
            f"localhost:8000:127.0.0.1:{port}",
            "--write-out",
            "\n__STATUS__%{http_code}",
            *args,
        ],
        capture_output=True,
        timeout=55,
    )
    assert proc.returncode == 0, proc.stderr.decode(errors="replace")[:130]
    raw, code = proc.stdout.rsplit(b"\n__STATUS__", 1)
    status = int(code)
    if raw.startswith(b"HTTP/"):
        header, _, body = raw.partition(b"\r\n\r\n")
    else:
        header = b""
        body = raw
    if "--output" in args:
        body = Path(args[args.index("--output") + 1]).read_bytes()
    path = url.path
    if page == "http/exceptions":
        assert status == 500 and body
    elif page == "validation/constraints-and-reference":
        wanted = 422 if n in {92, 94, 96, 98} else 200
        assert status == wanted, (status, body[:100])
        parsed = json.loads(body)
        if wanted == 422:
            assert parsed["errors"]["value"][0]["rule"] in {
                "file",
                "image",
                "mimetypes",
                "dimensions",
            }
        elif n == 1:
            assert parsed == {"value": 1}
        else:
            assert parsed["filename"] and parsed["size"] > 0
    elif page == "authentication/personal-access-tokens":
        assert status == 200 and (
            json.loads(body).get("revoked") is True
            if path.endswith("current-token")
            else json.loads(body)["reports"][0]["id"] == 1
        ), (path, status)
    elif page == "authentication/policies":
        assert status == 200 and json.loads(body), (path, status)
    elif page == "mcp/http-and-clients":
        assert status == 200 and b"2026-07-28" in body
    elif status == 303:
        assert path.endswith("go-to-product") and b"location:" in header.lower()
    elif status == 204:
        assert not body
    else:
        assert 200 <= status < 300 and body, (path, status, body[:100])
        if path.endswith("urlencoded"):
            assert json.loads(body) == json.loads(page_blocks(b.page)[4].code)
        elif path.endswith("/stream"):
            assert (
                json.loads(body)["sha256"]
                == sha256(Path("notes.txt").read_bytes()).hexdigest()
            )
        elif path.endswith("/events") or path.endswith("/progress"):
            assert b"event:" in body and b"data:" in body
        elif path.endswith("/msgpack"):
            import msgspec

            assert msgspec.msgpack.decode(body)
        elif path.endswith("/report") or path.endswith("/download"):
            assert body == b"id,name\n1,Ada\n"
        elif path.endswith("/xml"):
            assert b"product" in body.lower() or "user" in json.dumps(json.loads(body))
        elif path.endswith("/preferences"):
            assert b"theme=dark" in header
        elif path.endswith("/preview") and page == "validation/controllers-and-http":
            assert json.loads(body) == {"quantity": 12}
    from web_payload import verify

    verify(page, n, path, args, status, header, body)
    return f"{args[args.index('-X') + 1] if '-X' in args else 'HTTP'} {path} → {status}, {len(body)} bytes"


def console_case(b, cmds, origin):
    import orionis

    core = Path(orionis.__file__).resolve().parents[1]
    exe = Path(sys.executable).parent
    env = {
        **os.environ,
        "PATH": str(exe) + os.pathsep + os.environ.get("PATH", ""),
        "VIRTUAL_ENV": str(exe.parent),
        "UV_NO_PROJECT": "1",
        "UV_NO_SYNC": "1",
        "UV_OFFLINE": "1",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1",
    }
    observations = []
    for idx, tokens in enumerate(cmds):
        with TemporaryDirectory(dir=Path.cwd()) as folder:
            directory = Path(folder)
            env["PYTHONPATH"] = str(directory) + os.pathsep + os.environ["PYTHONPATH"]

            def file(path, data):
                f = directory / path
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(data, "utf8")
                if f.suffix == ".py":
                    for parent in f.parents:
                        if parent == directory:
                            break
                        (parent / "__init__.py").touch()

            # Migrations, the seed and generated model share the Full starter layout.
            for name in ("app", "database", "resources"):
                source = core / name
                if source.exists():
                    shutil.copytree(
                        source,
                        directory / name,
                        ignore=shutil.ignore_patterns(
                            "__pycache__",
                            "*.pyc",
                            *(
                                ("global_middleware.py",)
                                if slug(b) == "http/middleware"
                                else ()
                            ),
                        ),
                    )
            file(
                "bootstrap/app.py",
                "from pathlib import Path\nfrom orionis import Application\napp=Application(base_path=Path.cwd()).create()\n",
            )
            shutil.copyfile(core / "reactor", directory / "reactor")
            env["DB_DATABASE"] = str(directory / "app.sqlite")
            if slug(b) == "authentication" and idx > 0:
                # Copy the preceding isolated database, rather than touching a user's application.
                if Path("full-command-sequence.sqlite").exists():
                    shutil.copyfile("full-command-sequence.sqlite", env["DB_DATABASE"])
            if any("mcp:" in word for word in tokens) or (
                "route:list" in tokens and slug(b).startswith("mcp/")
            ):
                file(
                    "app/mcp/servers/demo_server.py",
                    pyblocks(b.page.split("/")[0] + "/mcp/servers-and-routes")[1].code,
                )
                file(
                    "routes/ai.py",
                    pyblocks(b.page.split("/")[0] + "/mcp/servers-and-routes")[2].code,
                )
                file(
                    "bootstrap/app.py",
                    "from pathlib import Path\nfrom orionis import Application\napp=Application(base_path=Path.cwd()).withRouting(ai='routes/ai.py').create()\n",
                )
            if slug(b) == "realtime/routing-and-lifecycle" and "route:list" in tokens:
                for rel in (
                    "app/http/controllers/live_demo_controller.py",
                    "app/realtime/status_hub.py",
                    "routes/live_ws.py",
                    "routes/live_events.py",
                ):
                    file(rel, Path(rel).read_text("utf8"))
                file(
                    "bootstrap/app.py",
                    "from pathlib import Path\nfrom orionis import Application\napp=Application(base_path=Path.cwd()).withRouting(web='routes/live_events.py',websocket='routes/live_ws.py').create()\n",
                )
            if slug(b) == "http/routing" and "route:list" in tokens:
                route = next(
                    pb.code
                    for pb in pyblocks(b.page)
                    if "async def list_products()" in pb.code
                )
                file("routes/web.py", route)
                file(
                    "bootstrap/app.py",
                    "from pathlib import Path\nfrom orionis import Application\napp=Application(base_path=Path.cwd()).withRouting(web='routes/web.py').create()\n",
                )
            if "clear:views" in tokens:
                file("storage/framework/views/nested/probe.cache", "compiled fixture")
                file("storage/framework/views/nested/keep.html", "template fixture")
            if slug(b) in ("mcp/testing", "http-client") and "test" in tokens:
                locale = b.page.split("/")[0]
                if slug(b) == "mcp/testing":
                    file(
                        "tests/integration/test_greeting_mcp.py",
                        pyblocks(locale + "/mcp/testing")[0].code,
                    )
                else:
                    pb = pyblocks(locale + "/http-client")
                    file("app/services/catalog_lookup.py", pb[0].code)
                    file("config/http_client.py", pb[2].code)
                    file("tests/test_http_client.py", pb[3].code)
            argv = list(tokens)
            if argv[0] == "orionis":
                argv[0] = str(exe / ("orionis.exe" if os.name == "nt" else "orionis"))
            if argv[0] == "python":
                argv[0] = sys.executable
            if argv[:3] == ["uv", "run", "python"]:
                argv[2] = sys.executable
            if "serve" in argv or "granian" in argv:
                from web_local import run_server_command

                observations.append(run_server_command(argv, directory, env))
                continue
            if slug(b) == "http-client/integrations":
                from web_local import configure_catalog

                configure_catalog(file, b, origin)
            before = {
                str(p.relative_to(directory)): p.read_bytes()
                for p in directory.rglob("*.py")
            }
            if "mcp:start" in argv:
                from web_local import stdio_exchange

                stdio_exchange(argv, directory, env, page_blocks(b.page)[3].code)
                observations.append(
                    "stdio devolvió discover-1 con el protocolo 2026-07-28 antes de cerrar stdin"
                )
                continue
            inputdata = (
                (page_blocks(b.page)[3].code.rstrip() + "\n").encode()
                if "mcp:start" in argv
                else b""
            )
            run = subprocess.run(
                argv,
                cwd=directory,
                env=env,
                input=inputdata,
                capture_output=True,
                timeout=95,
            )
            text = (run.stdout + run.stderr).decode("utf8", errors="replace")
            assert run.returncode == 0, (run.returncode, text[-330:])
            if any(x.startswith("make:") for x in argv) and "--help" not in argv:
                updated = [
                    p.relative_to(directory).as_posix()
                    for p in directory.rglob("*.py")
                    if p.name != "__init__.py"
                    and before.get(str(p.relative_to(directory))) != p.read_bytes()
                ]
                assert updated, (argv[-2:], text[-190:])
                for name in updated:
                    compile((directory / name).read_text("utf8"), name, "exec")
                observations.append("generó " + ", ".join(updated))
            elif any(
                x in argv
                for x in ("migrate", "auth:migrate", "session:migrate", "seed")
            ):
                with closing(sqlite3.connect(env["DB_DATABASE"])) as conn:
                    tables = [
                        r[0]
                        for r in conn.execute(
                            "SELECT name FROM sqlite_master WHERE type='table'"
                        )
                    ]
                    if "seed" in argv:
                        assert "users" in tables
                        assert conn.execute(
                            "SELECT COUNT(*) FROM users WHERE email=?",
                            ("admin@example.com",),
                        ).fetchone() == (1,)
                        observations.append(
                            "seed creó el usuario administrador del starter"
                        )
                    elif "session:migrate" in argv:
                        assert any("session" in s for s in tables)
                    elif "auth:migrate" in argv:
                        assert any("token" in s or "role" in s for s in tables)
                    else:
                        assert "users" in tables
                if slug(b) == "authentication":
                    shutil.copyfile(env["DB_DATABASE"], "full-command-sequence.sqlite")
                observations.append("SQLite contiene " + ", ".join(tables[:5]))
            elif "test" in argv:
                assert "PASSED" in text and "FAILED" not in text
                observations.append("caso documental aprobado")
            else:
                assert text.strip() and "Traceback" not in text, (
                    argv[-2:],
                    text[-170:],
                )
                if "--help" in argv:
                    assert "usage" in text.lower() or "options" in text.lower()
                if "clear:views" in argv:
                    assert (
                        not (
                            directory / "storage/framework/views/nested/probe.cache"
                        ).exists()
                        and (
                            directory / "storage/framework/views/nested/keep.html"
                        ).is_file()
                    )
                    observations.append(
                        "eliminó el .cache anidado y conservó keep.html"
                    )
                if "route:list" in argv:
                    wanted = {
                        "http/routing": ("/products",),
                        "mcp/servers-and-routes": ("/mcp/demo",),
                        "realtime/routing-and-lifecycle": (
                            "/live/socket",
                            "/live/hubs",
                            "/live/jobs",
                        ),
                    }[slug(b)]
                    assert all(item in text for item in wanted), [
                        item for item in wanted if item not in text
                    ]
                    observations.append("la tabla incluyó " + ", ".join(wanted))
                if "bootstrap:config" in argv:
                    config = directory / "config/http_client.py"
                    assert config.is_file() and "HttpClient" in config.read_text(
                        "utf8"
                    ), config.name
                    observations.append(
                        "generó config/http_client.py con el perfil de configuración"
                    )
                if "mcp:list" in argv:
                    assert "demo" in text.lower()
                if "catalog:check" in argv or "check_catalog.py" in argv:
                    assert "Notebook" in text
                if "-c" in argv:
                    assert "ProfileController True" in text
                observations.append(
                    "salida de " + (" ".join(tokens[:4])) + " verificada"
                )
    return b.result(
        "ejecutado", "Proyecto Full temporal. " + "; ".join(observations) + "."
    )


async def check(b, client, origin):
    cmds = commands(b.code)
    if not cmds:
        raise ValueError("No hay un comando ejecutable")
    if all(c[0].lower() in ("curl", "curl.exe") for c in cmds):
        items = [await asyncio.to_thread(curl, b, c, origin) for c in cmds]
        return b.result(
            "ejecutado",
            "curl real contra Granian de loopback: " + "; ".join(items) + ".",
        )
    if cmds[0][0] in {"node", "npm"}:
        from web_local import node_command

        return await asyncio.to_thread(node_command, b, cmds)
    return await asyncio.to_thread(console_case, b, cmds, origin)
