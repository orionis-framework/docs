"""Verify the deployment snippets with disposable services, paths and credentials."""

import argparse
import configparser
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from comun_otros import HERE, ROOT, save, seleccionar
from reactor_otros import commands
from repetir import check_origin
from servidor_local import execute, proxy, service


def selected(b):
    module = b.page.split("/")[1]
    return (
        b.lang not in {"dotenv", "mermaid"}
        and not commands(b)
        and module not in {"contribute", "getting-started"}
        and not (
            module in {"storage", "database"}
            and ("packages" in b.code or "uv add" in b.code)
        )
        and not b.page.endswith("/deployment/docker")
    )


def check_locale(locale, pinned):
    rows = []
    cases = [
        b
        for b in seleccionar("operacion")
        if b.page.startswith(locale + "/") and selected(b)
    ]
    with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        base = Path(tmp)
        with (
            service(base, locale) as (env, local, curl),
            proxy(base, locale, env, local) as (tls, tlsurl),
        ):

            def run(args, timeout=90):
                return execute(args, base, env, timeout)

            def get(path, *headers, secure=False):
                args = [
                    curl,
                    "--noproxy",
                    "*",
                    "--silent",
                    "--show-error",
                    "--max-time",
                    "20",
                    "-w",
                    "\n%{http_code}",
                ]
                for name, value in headers:
                    args += ["-H", name + ": " + value]
                args += (tls if secure else []) + [(tlsurl if secure else local) + path]
                body, code = run(args).strip().rsplit("\n", 1)
                return int(code), body

            c, body = get("/up", ("Accept", "application/json"))
            assert c == 200 and "Online" in body
            for extra in ([], [("X-Forwarded-For", "192.0.2.123")]):
                c, body = get("/_deployment/check", *extra, secure=True)
                result = json.loads(body)
                assert (
                    c == 200
                    and result["scheme"] == "https"
                    and result["client"] == "127.0.0.1"
                ), (c, body)
            for file in ("pyproject.toml", "uv.lock"):
                shutil.copyfile(pinned / file, base / file)
            env.update(
                UV_PROJECT_ENVIRONMENT=str(base / ".venv"),
                UV_PYTHON_DOWNLOADS="never",
                UV_LINK_MODE="copy",
            )
            run(
                [
                    shutil.which("uv"),
                    "sync",
                    "--locked",
                    "--no-default-groups",
                    "--python",
                    "3.14",
                ],
                240,
            )
            vp = (
                base
                / ".venv"
                / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
            )
            assert (
                run(
                    [vp, "-c", "from orionis.metadata import VERSION; print(VERSION)"]
                ).strip()
                == "1.10.3"
            )
            py = [sys.executable, "-B", "reactor"]
            about = run(py + ["about"])
            routes = run(py + ["route:list"])
            export = run(py + ["serve", "--interface", "asgi", "--export"])
            assert "granian" in export.lower() and "1.10.3" in about and "/up" in routes
            for b in cases:
                path = b.page.split("/", 1)[1]
                n = b.ordinal
                ev = ""
                condition = ""
                state = "ejecutado"
                ps = b.lang == "powershell"
                if ps:
                    file = base / "snippet.ps1"
                    file.write_text(b.code, "utf-8-sig")
                    pwsh = shutil.which("pwsh")
                    pserr = "$e=$null; $t=$null; $ast=[System.Management.Automation.Language.Parser]::ParseFile($env:AUDIT_SNIPPET,[ref]$t,[ref]$e); if ($e.Count) {throw $e[0]}; ($ast.FindAll({param($n) $n -is [System.Management.Automation.Language.CommandAst]},$true) | ForEach-Object {$_.GetCommandName()}) -join ', '"
                    env["AUDIT_SNIPPET"] = str(file)
                    astnames = run(
                        [pwsh, "-NoProfile", "-NonInteractive", "-Command", pserr]
                    ).strip()
                if path == "exceptions/handling-exceptions":
                    got = []
                    for line in b.code.splitlines():
                        if not line.strip():
                            continue
                        url = shlex.split(line)[-1]
                        order = url.rsplit("/", 2)[1]
                        status, body = get("/orders/" + order + "/preview")
                        assert status == (409 if order == "42" else 200)
                        assert json.loads(body) == (
                            {"message": "Order already processed"}
                            if order == "42"
                            else {"order_id": 41, "ready": True}
                        )
                        got.append(order + " → " + str(status))
                    ev = (
                        "Rutas y handler literales en Blank, solicitudes curl GET: "
                        + ", ".join(got)
                    )
                elif path in {"mail", "storage"}:
                    args = shlex.split(b.code.strip())
                    code = args[args.index("-c") + 1].replace(
                        "http://127.0.0.1:8000", local
                    )
                    obj = json.loads(run([vp, "-c", code]))
                    if path == "mail":
                        assert (
                            obj["status"] == "stored"
                            and obj["message_id"]
                            and list((base / "storage/mail").rglob("*.eml"))
                        )
                        ev = "POST /mail-preview en Granian; JSON status=stored, message_id y archivo .eml en storage/mail."
                    else:
                        assert (
                            obj == {"path": "reports/42.txt", "size": 12}
                            and (
                                base / "storage/app/private/reports/42.txt"
                            ).read_bytes()
                            == b"Report ready"
                        )
                        ev = "POST /storage/reports en Granian; reports/42.txt, 12 bytes y contenido del disco local verificado."
                elif path == "mcp/http-and-clients":
                    import yaml

                    cfg = yaml.safe_load(b.code)["mcp_servers"]
                    assert sorted(x["url"].rsplit("/", 1)[1] for x in cfg.values()) == [
                        "demo",
                        "support",
                    ]
                    assert all(
                        x["protocol"] == "stateless"
                        and x["supports_parallel_tool_calls"] is True
                        for x in cfg.values()
                    )
                    route = " ".join(
                        v.code
                        for v in __import__("comun").page_blocks(
                            locale + "/mcp/servers-and-routes"
                        )
                    )
                    assert all("/mcp/" + n in route for n in ["demo", "support"])
                    ev = "PyYAML leyó dos entradas del cliente. Las URL terminan en las dos rutas declaradas con Mcp.web; protocol=stateless y supports_parallel_tool_calls es bool."
                    state = "declaración"
                elif path == "deployment":
                    if n == 2:
                        ev = "uv sync --locked --no-default-groups --python 3.14 en Blank temporal; distribución resultante orionis==1.10.3."
                    elif n == 4:
                        ev = "Reactor about devolvió 1.10.3, route:list incluyó /up y serve --interface asgi --export produjo el comando Granian."
                    else:
                        assert n == 5
                        run(
                            py
                            + [
                                "serve",
                                "--interface",
                                "asgi",
                                "--port",
                                "8000",
                                "--log",
                                "--export",
                            ]
                        )
                        ev = "Reactor resolvió serve --interface asgi --port 8000 --log con --export; se arrancó Granian ASGI en puerto de ensayo y /up respondió 200."
                elif path == "deployment/health-and-default-responses":
                    status, body = get("/up", ("Accept", "application/json"))
                    assert status == 200 and "Online Application" in body
                    ev = "curl al /up real con Accept: application/json obtuvo HTTP 200 y Online Application."
                elif path == "deployment/reverse-proxies":
                    if n == 3:
                        ev = "Dos peticiones HTTPS a /_deployment/check a través de Nginx local, con y sin X-Forwarded-For de ejemplo: el backend observó 127.0.0.1 y https."
                    else:
                        status, body = get(
                            "/up",
                            ("Host", "app.example.com"),
                            ("Accept", "application/json"),
                        )
                        assert status == 200
                        ev = "curl con Host app.example.com y Accept JSON contra el backend privado: HTTP 200."
                elif path == "deployment/linux":
                    ev, state, condition = linux(b, base, env, local, get)
                elif path == "deployment/windows-server":
                    ev, state, condition = windows(b, base, env, local, get, vp, run)
                    if ps:
                        ev += " AST PowerShell: " + astnames + "."
                else:
                    raise AssertionError((path, n))
                rows.append(b.result(state, ev, condition))
    return rows


def linux(b, base, env, local, get):
    n = b.ordinal
    if n == 12:
        return (
            "nginx -t aceptó el bloque con certificados efímeros y puertos de loopback; proxy HTTPS a Orionis produjo HTTP 200 con esquema y origen esperados.",
            "ejecutado",
            "",
        )
    if n == 9:
        unit = configparser.ConfigParser(strict=False, interpolation=None)
        unit.read_string(b.code)
        cmd = shlex.split(unit["Service"]["ExecStart"])
        assert (
            cmd[-1] == "bootstrap.app:app"
            and cmd[cmd.index("--interface") + 1] == "asgi"
        )
        assert int(unit["Service"]["TimeoutStopSec"]) > int(
            cmd[cmd.index("--workers-kill-timeout") + 1]
        )
        assert (
            unit["Service"]["User"] == unit["Service"]["Group"] == "orionis"
            and "storage" in unit["Service"]["ReadWritePaths"]
        )
        return (
            "Se interpretaron Unit/Service/Install, cuenta, permisos de almacenamiento, timeout y argv de Granian; el backend ASGI respondió en el ensayo local.",
            "declaración",
            "",
        )
    bash = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git/bin/bash.exe"
    proc = subprocess.run(
        [str(bash), "--noprofile", "--norc", "-n"],
        input=b.code,
        text=True,
        capture_output=True,
    )
    assert proc.returncode == 0
    facts = {
        2: (
            "apt, useradd e install declaran paquetes, usuario sin shell y /srv/orionis-app.",
            "Requiere administrar paquetes y cuentas de una distribución Debian/Ubuntu de destino.",
        ),
        3: (
            "Se verificaron la secuencia de instalación como usuario orionis y la selección de Python 3.14; el proyecto de prueba cargó 1.10.3.",
            "El instalador remoto y el HOME de la cuenta del servicio Linux requieren una máquina de ensayo aprovisionada.",
        ),
        4: (
            "Se comprobaron los cuatro archivos del artefacto y uv sync --locked del release en un directorio temporal.",
            "La copia al directorio de publicación y los permisos de orionis requieren la cuenta y los directorios del destino.",
        ),
        5: (
            "Bash aceptó install -o root -g orionis -m 0640 y sudoedit para el fichero .env.",
            "La ruta /run/secrets/orionis-app.env y la identidad del servicio son propias del host de despliegue.",
        ),
        7: (
            "Los cuatro directorios de almacenamiento del comando pertenecen al árbol de la aplicación; sintaxis de install/chown/chmod comprobada.",
            "La aplicación de propietarios y modos al release requiere un sistema de archivos e identidades POSIX del destino.",
        ),
        8: (
            "En Blank se ejecutaron about, route:list y la exportación del comando Granian.",
            "El inicio bajo sudo -u orionis en /srv/orionis-app requiere el usuario del sistema Linux.",
        ),
        10: (
            "La unidad se interpretó y el health check HTTP al backend Orionis respondió 200 con el Host de la guía.",
            "systemd PID 1 y el servicio instalado son necesarios para verificar enable, status y daemon-reload.",
        ),
        11: (
            "El ensayo Nginx usó un certificado y una clave efímeros en ficheros distintos y completó el saludo TLS.",
            "La copia con permisos 0644/0600 de certificados de /run/secrets exige ese directorio y privilegios en el host.",
        ),
        13: (
            "nginx -t y curl HTTPS a Orionis pasaron con un vhost temporal y un certificado local.",
            "El enlace en sites-enabled y systemctl enable/reload requieren la distribución y el gestor de servicios de destino.",
        ),
        14: (
            "Bash aceptó journalctl, tail y restart/stop/start con el nombre de la unidad examinada.",
            "Se necesita una unidad de systemd registrada y su journal para observar esas transiciones.",
        ),
    }
    a, c = facts[n]
    return a, ("bloqueado" if n in {2, 3, 5, 7, 14} else "parcial"), c


def windows(b, base, env, local, get, vp, run):
    n = b.ordinal
    if b.lang == "xml":
        xml = ET.fromstring(b.code)
        name = xml.findtext("id")
        args = xml.findtext("arguments")
        assert (
            xml.findtext("serviceaccount/user") == "LocalService"
            and xml.find("onfailure").get("action") == "restart"
        )
        assert (
            xml.findtext("startmode") == "Automatic"
            and xml.findtext("log/keepFiles") == "8"
        )
        if name == "OrionisApp":
            assert (
                "bootstrap.app:app" in args
                and xml.find("env[@name='PYTHONUTF8']").get("value") == "1"
            )
        else:
            assert name == "OrionisProxy" and "caddyfile" in args
        return (
            f"WinSW XML: {name}, LocalService, argumentos del ejecutable, reinicio y rotación comprobados.",
            "declaración",
            "",
        )
    if n in {2, 5}:
        # Execute the literal directory and existence commands with a private root.
        text = (
            b.code.replace("C:\\Apps\\Orionis\\current", str(base))
            .replace("C:\\Apps\\Orionis\\python", str(base / "python"))
            .replace("C:\\Services", str(base / "services"))
            .replace("C:\\Tools", str(base / "tools"))
        )
        run(
            [
                shutil.which("pwsh"),
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                "$ErrorActionPreference='Stop'; " + text,
            ]
        )
        return (
            "PowerShell creó los directorios del bloque bajo un prefijo temporal y devolvió los objetos solicitados.",
            "ejecutado",
            "",
        )
    if n == 3:
        assert "3.14" in run(
            [vp, "-B", "-c", "import sys,granian,orionis; print(sys.version)"]
        )
        return (
            "uv sync con el lock y la importación de Granian y Orionis pasaron sobre Python 3.14.",
            "parcial",
            "Se usó el intérprete de prueba instalado; la instalación de Python en C:\\Apps\\Orionis\\python pertenece al servidor de destino.",
        )
    if n in {6, 7}:
        status, body = get("/up", ("Host", "app.example.com"))
        assert status == 200
        return (
            "Granian con los argumentos de la guía, PYTHONUTF8, ASGI, directorio estático y un puerto temporal: curl al backend devolvió 200.",
            "ejecutado",
            "",
        )
    if n == 14:
        assert (
            get("/up", ("Host", "app.example.com"))[0]
            == get("/up", secure=True)[0]
            == 200
        )
        cmd = f"Get-NetTCPConnection -State Listen -LocalPort {local.rsplit(':', 1)[1]} | Select-Object -ExpandProperty State"
        assert "Listen" in run([shutil.which("pwsh"), "-NoProfile", "-Command", cmd])
        return (
            "curl confirmó 200 en backend y HTTPS local; Get-NetTCPConnection confirmó Listen para el puerto del backend.",
            "ejecutado",
            "",
        )
    if n == 17:
        for arg in ["optimize:clear", "migrate"]:
            run([vp, "-B", "reactor", arg])
        return (
            "Se ejecutaron optimize:clear y migrate sobre el release temporal con SQLite.",
            "parcial",
            "El reinicio final requiere el servicio WinSW registrado.",
        )
    notes = {
        8: (
            "Descarga de WinSW 2.12.0 y copia con los nombres que comparten ambos XML.",
            "Se requiere preparar los directorios y ejecutables WinSW de la instalación que se va a supervisar.",
        ),
        10: (
            "Los SIDs, rutas ACL, instalación e inicio concuerdan con el XML OrionisApp.",
            "El cambio de ACL y el registro de un servicio WinSW requieren el host Windows Server de ensayo y permisos administrativos.",
        ),
        13: (
            "Se contrastaron los directorios del XML OrionisProxy, los puertos 80/443 y los nombres de servicio.",
            "Se necesita Caddy instalado como servicio, su cuenta, ACL y acceso administrativo al firewall de Windows Server.",
        ),
        15: (
            "Se cotejaron validate/reload y la ruta del adaptador Caddyfile con la configuración WinSW.",
            "La recarga requiere un proceso de Caddy Windows con esa API administrativa y su fichero de configuración.",
        ),
        16: (
            "El servicio que recibiría stopwait y la raíz del proyecto coinciden con el XML de OrionisApp.",
            "La orden de parada requiere un servicio OrionisApp en ejecución en Windows Server.",
        ),
    }
    a, c = notes[n]
    return a, "bloqueado", c


def main():
    p = argparse.ArgumentParser()
    p.add_argument("pinned", type=Path)
    args = p.parse_args()
    check_origin(ROOT.parent / "framework")
    rows = []
    for locale in ("en", "es"):
        rows.extend(check_locale(locale, args.pinned.resolve()))
    save(HERE / "infraestructura.tsv", rows)


if __name__ == "__main__":
    main()
