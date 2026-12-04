"""Aislamiento del ejecutable CLI, el catálogo HTTP y la instalación npm del cliente."""

from contextlib import contextmanager
from hashlib import sha1
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from threading import Thread
from time import sleep

import httpx
from comun import page_blocks as pyblocks
from web_cliente import install_client


def stdio_exchange(argv, directory, env, request):
    from concurrent.futures import ThreadPoolExecutor

    p = subprocess.Popen(
        argv,
        cwd=directory,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf8",
        errors="replace",
    )

    def receive():
        for line in p.stdout:
            if line.strip().startswith("{"):
                value = json.loads(line)
                if value.get("id") == "discover-1":
                    return value
        raise ValueError("El proceso MCP cerró stdout antes de responder a discover-1")

    with ThreadPoolExecutor(max_workers=1) as pool:
        try:
            p.stdin.write(request.rstrip() + "\n")
            p.stdin.flush()
            msg = pool.submit(receive).result(timeout=75)
            assert "2026-07-28" in msg["result"]["supportedVersions"]
            p.stdin.close()
            p.wait(timeout=10)
        finally:
            if p.poll() is None and os.name == "nt":
                subprocess.run(
                    ["taskkill.exe", "/PID", str(p.pid), "/T", "/F"],
                    capture_output=True,
                )
            if p.poll() is None:
                p.kill()
            p.wait(timeout=5)


def run_server_command(argv, cwd, env):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    if "granian" in argv:
        argv[argv.index("--port") + 1] = str(port)
    else:
        argv += ["--host", "127.0.0.1", "--port", str(port)]
    with (cwd / "preview.log").open("w", encoding="utf8") as log:
        p = subprocess.Popen(
            argv, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT
        )
        try:
            for i in range(95):
                if p.poll() is not None:
                    break
                try:
                    r = httpx.get(
                        f"http://127.0.0.1:{port}/up", timeout=0.5, trust_env=False
                    )
                    if r.status_code == 200:
                        return "el proceso atendió GET /up con 200 en un puerto de loopback libre"
                except httpx.HTTPError:
                    pass
                sleep(0.15)
            raise RuntimeError(
                (cwd / "preview.log").read_text("utf8", errors="replace")[-230:]
            )
        finally:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill.exe", "/PID", str(p.pid), "/T", "/F"],
                    capture_output=True,
                )
            else:
                p.terminate()
            p.wait(timeout=9)


def configure_catalog(file, b, origin):
    page = pyblocks(b.page)
    file(
        "app/services/catalog.py",
        page[0].code
        + """

documented_product_name = product_name
async def product_name(http, product_id):
    from orionis.support.facades import Http
    local_reply = Http.response({"data": {"name": "Notebook"}})
    async with Http.fake({("GET", "https://catalog.example.test/products/42"): local_reply}) as history:
        name = await documented_product_name(http, product_id)
        history.assertSentCount(1)
        return name
""",
    )
    file("app/console/commands/catalog_check_command.py", page[3].code)
    file("check_catalog.py", page[6].code)
    bootstrap = "from pathlib import Path\nfrom orionis import Application\n"
    bootstrap += "app=Application(base_path=Path.cwd()).withConfigHttpClient(allowed_origins=('https://catalog.example.test',),clients={'catalog':{'base_url':'https://catalog.example.test'}}).create()\n"
    file("bootstrap/app.py", bootstrap)


@contextmanager
def registry(pkg):
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as tar:
        for f in ("package.json", "orionis-realtime.js", "index.d.ts"):
            tar.add(pkg / f, arcname="package/" + f)
    blob = data.getvalue()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path.endswith("client.tgz"):
                body = blob
                kind = "application/octet-stream"
            else:
                base = json.loads((pkg / "package.json").read_text("utf8"))
                base["dist"] = {
                    "tarball": f"http://127.0.0.1:{self.server.server_port}/client.tgz",
                    "shasum": sha1(blob).hexdigest(),
                }
                body = json.dumps(
                    {
                        "name": base["name"],
                        "dist-tags": {"latest": base["version"]},
                        "versions": {base["version"]: base},
                    }
                ).encode()
                kind = "application/json"
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join(timeout=2)


def node_command(b, commands):
    pkg = install_client()
    with TemporaryDirectory(dir=Path.cwd()) as t:
        cwd = Path(t)
        (cwd / "package.json").write_text(
            '{"name":"orionis-docs-check","private":true}', "utf8"
        )
        if commands[0][0] == "node":
            shutil.copytree(
                pkg, cwd / "node_modules/@orionis-framework/realtime-client"
            )
            subprocess.run(
                commands[0], cwd=cwd, check=True, capture_output=True, timeout=12
            )
            assert (cwd / "storage/app/public/js/orionis-realtime.js").read_bytes() == (
                pkg / "orionis-realtime.js"
            ).read_bytes()
            return b.result(
                "ejecutado",
                "Node copió el módulo desde el paquete 1.0.1 al disco público y se compararon los bytes.",
            )
        with registry(pkg) as url:
            (cwd / "user.npmrc").write_text("", encoding="utf8")
            (cwd / "global.npmrc").write_text("", encoding="utf8")
            env = {
                **os.environ,
                "npm_config_registry": url,
                "npm_config_userconfig": str(cwd / "user.npmrc"),
                "npm_config_globalconfig": str(cwd / "global.npmrc"),
                "npm_config_cache": str(cwd / "cache"),
                "npm_config_audit": "false",
                "npm_config_fund": "false",
                "npm_config_ignore_scripts": "true",
                "npm_config_update_notifier": "false",
                "NO_PROXY": "127.0.0.1,localhost",
                "npm_config_fetch_retries": "0",
            }
            cmd = [
                shutil.which("npm.cmd" if os.name == "nt" else "npm"),
                *commands[0][1:],
            ]
            subprocess.run(
                cmd, cwd=cwd, env=env, check=True, capture_output=True, timeout=100
            )
            installed = cwd / "node_modules/@orionis-framework/realtime-client/"
            assert (
                json.loads((installed / "package.json").read_text("utf8"))["version"]
                == "1.0.1"
            )
            assert (installed / "orionis-realtime.js").read_bytes() == (
                pkg / "orionis-realtime.js"
            ).read_bytes()
        return b.result(
            "ejecutado",
            "npm instaló el tarball del tag 1.0.1 desde un registro npm temporal de loopback. Se cotejaron versión y bytes del módulo.",
        )
