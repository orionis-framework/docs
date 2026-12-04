"""Complementar los casos Windows con WinSW 2.12.0, ACL en memoria y Caddy 2.10.2."""

import argparse
from contextlib import contextmanager
from hashlib import sha256, sha512
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import re
import socket
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
import time
from urllib.request import urlopen
from uuid import uuid4
import zipfile

from comun_otros import HERE, page_blocks, save


def quote(path):
    return "'" + str(path).replace("'", "''") + "'"


def powershell(code, cwd):
    source = (
        "$ErrorActionPreference='Stop'\n$ProgressPreference='SilentlyContinue'\n" + code
    )
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", source],
        cwd=cwd,
        capture_output=True,
        timeout=100,
    )
    return result.returncode, (result.stdout + result.stderr).decode(
        "utf8", errors="replace"
    ).strip()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def caddy_binary(cache):
    base = "https://github.com/caddyserver/caddy/releases/download/v2.10.2/"
    archive = cache / "caddy.zip"
    checksums = cache / "checksums.txt"
    for path, url in [
        (archive, "caddy_2.10.2_windows_amd64.zip"),
        (checksums, "caddy_2.10.2_checksums.txt"),
    ]:
        if not path.is_file():
            with urlopen(base + url, timeout=90) as reply:
                path.write_bytes(reply.read())
    digest = sha512(archive.read_bytes()).hexdigest()
    assert re.search(
        r"(?im)^" + digest + r"\s+\*?caddy_2\.10\.2_windows_amd64\.zip\s*$",
        checksums.read_text("utf8"),
    )
    with zipfile.ZipFile(archive) as z:
        binary = next(n for n in z.namelist() if Path(n).name == "caddy.exe")
        target = cache / "caddy.exe"
        target.write_bytes(z.read(binary))
    return target


def acl_in_memory(code, cwd):
    # Parse only the grant clauses and feed the SIDs and rights to Windows in memory.
    payload = []
    for line in code.replace("`\n", " ").splitlines():
        if not line.startswith("icacls "):
            continue
        aces = re.findall(r"'\*(S-[\d-]+):\(OI\)\(CI\)(RX|F|M)'", line)
        assert aces, line
        payload += ["$acl=[System.Security.AccessControl.DirectorySecurity]::new()"]
        for sid, permission in aces:
            rights = {"RX": "ReadAndExecute", "M": "Modify", "F": "FullControl"}[
                permission
            ]
            payload += [
                f"$sid=[System.Security.Principal.SecurityIdentifier]::new('{sid}')",
                f"$rule=[System.Security.AccessControl.FileSystemAccessRule]::new($sid,'{rights}','ContainerInherit,ObjectInherit','None','Allow')",
                "$acl.AddAccessRule($rule)",
            ]
        payload += ["$acl.GetSecurityDescriptorSddlForm('Access')"]
    status, text = powershell("\n".join(payload), cwd)
    assert status == 0 and text.count("D:") == 4, (status, text[-120:])
    return "Windows construyó cuatro DACL en memoria con los SID y derechos de las cláusulas icacls."


@contextmanager
def upstream(message):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            assert self.path == "/up"
            body = message.encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join(timeout=5)


def proxy_case(b, config, exe, work):
    cfg = work / "Caddyfile"
    env = {
        **os.environ,
        "APPDATA": str(work / "data"),
        "LOCALAPPDATA": str(work / "config"),
        "XDG_DATA_HOME": str(work / "data"),
        "XDG_CONFIG_HOME": str(work / "config"),
    }

    def command(verb):
        return [exe, verb, "--config", cfg, "--adapter", "caddyfile"]

    def run(verb):
        p = subprocess.run(
            command(verb), env=env, cwd=work, capture_output=True, timeout=35
        )
        assert not p.returncode, p.stderr.decode(errors="replace")[-170:]

    cfg.write_text(config, "utf8")
    run("validate")
    if b.ordinal == 13:
        note = acl_in_memory(b.code, work)
        return b.result(
            "parcial",
            note + " Caddy 2.10.2 validó el Caddyfile literal.",
            "Quedan la aplicación de ACL, la regla de firewall y la instalación e inicio como servicio.",
        )
    front, admin = free_port(), free_port()
    assert front != admin
    with upstream("before") as a, upstream("after") as z:

        def publish(backend):
            settings = "{\n admin 127.0.0.1:" + str(admin) + "\n auto_https off\n}\n"
            cfg.write_text(
                settings
                + config.replace(
                    "app.example.com", "http://127.0.0.1:" + str(front)
                ).replace("127.0.0.1:8000", "127.0.0.1:" + str(backend)),
                "utf8",
            )

        def probe(wanted):
            for _ in range(80):
                try:
                    with urlopen(f"http://127.0.0.1:{front}/up", timeout=1) as r:
                        if r.status == 200 and r.read() == wanted:
                            return
                except OSError:
                    pass
                time.sleep(0.15)
            raise AssertionError("La ruta no respondió " + repr(wanted))

        publish(a)
        with (work / "caddy.log").open("wb") as log:
            proc = subprocess.Popen(
                command("run"), env=env, cwd=work, stdout=log, stderr=subprocess.STDOUT
            )
            try:
                probe(b"before")
                publish(z)
                run("validate")
                run("reload")
                probe(b"after")
            finally:
                proc.terminate()
                proc.wait(timeout=10)
    return b.result(
        "ejecutado",
        "Caddy 2.10.2 validó el Caddyfile publicado. Se ejecutaron validate y reload con frontend, admin y dos upstreams aislados en loopback. La misma URL GET /up cambió de before a after tras la recarga.",
    )


def run(cache, target, blank):
    assert os.name == "nt"
    cache.mkdir(parents=True, exist_ok=True)
    binary = caddy_binary(cache)
    rows = []
    with TemporaryDirectory(prefix="orionis-windows-supervision-") as tmp:
        for locale in ("en", "es"):
            work = Path(tmp) / locale
            work.mkdir()
            orion = work / "orionis"
            orion.mkdir()
            caddy = work / "caddy"
            caddy.mkdir()
            page = {
                b.ordinal: b for b in page_blocks(locale + "/deployment/windows-server")
            }
            cfg = page[11].code
            b = page[8]
            from windows_uv import exercise

            rows.append(exercise(page[3], blank, work))
            cmd = b.code.replace(r"C:\Services\Orionis", str(orion)).replace(
                r"C:\Services\Caddy", str(caddy)
            )
            status, out = powershell(cmd, work)
            assert status == 0, out[-150:]
            first = orion / "orionis-service.exe"
            second = caddy / "caddy-service.exe"
            raw = first.read_bytes()
            digest = sha256(raw).hexdigest()
            assert raw[:2] == b"MZ" and raw == second.read_bytes()
            rows.append(
                b.result(
                    "ejecutado",
                    "PowerShell descargó el WinSW.NET461.exe oficial 2.12.0 en rutas temporales y ejecutó Copy-Item. Ambas copias PE tienen SHA-256 "
                    + digest
                    + ".",
                )
            )
            for n in (10, 13, 15, 16):
                b = page[n]
                if n == 10:
                    row = b.result(
                        "parcial",
                        acl_in_memory(b.code, work),
                        "Las ACL reales y la instalación y arranque de OrionisApp pertenecen al servidor de despliegue.",
                    )
                elif n in (13, 15):
                    row = proxy_case(b, cfg, binary, work)
                else:
                    ident = "OrionisAudit" + uuid4().hex
                    xml = page[9].code.replace("OrionisApp", ident)
                    first.with_suffix(".xml").write_text(xml, "utf8")
                    status, out = powershell(
                        "if(Get-Service -Name '"
                        + ident
                        + "' -ErrorAction SilentlyContinue){throw 'ID en uso'}; & "
                        + quote(first)
                        + " stopwait; $exitStatus=$LASTEXITCODE; Set-Location "
                        + quote(work)
                        + "; (Get-Location).Path; exit $exitStatus",
                        work,
                    )
                    assert str(work) in out and (status != 0 or "not" in out.lower()), (
                        status,
                        out[-150:],
                    )
                    row = b.result(
                        "parcial",
                        "WinSW procesó stopwait con un identificador sin registrar y Set-Location entró al directorio de despliegue temporal.",
                        "Detener un servicio en ejecución depende de haber registrado una instancia real.",
                    )
                rows.append(row)
            save(target, rows)
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument(
        "--blank",
        type=Path,
        required=True,
        help="Edición Blank con el lock de Orionis 1.10.3 para el bloque 3",
    )
    p.add_argument("--output", type=Path, default=HERE / "windows.tsv")
    a = p.parse_args()
    print(len(run(a.cache.resolve(), a.output, a.blank)))
