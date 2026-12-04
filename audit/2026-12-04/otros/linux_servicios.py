"""Reproduce Linux secret editing, journal and Nginx checks in isolated Debian containers."""

import argparse
from contextlib import contextmanager
import json
import re
import subprocess
import time
from uuid import uuid4

from comun_otros import HERE, page_blocks, read, save


DOCKERFILE = """FROM node:20-bookworm-slim
RUN apt-get -qq update && DEBIAN_FRONTEND=noninteractive apt-get -yqq --no-install-recommends install sudo systemd systemd-sysv nginx curl openssl ca-certificates util-linux && rm -rf /var/lib/apt/lists/*
"""


def docker(*args, stdin=None, check=True, timeout=60):
    p = subprocess.run(
        ["docker", *args],
        input=stdin.encode("utf8") if stdin is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout,
    )
    p.stdout = p.stdout.decode("utf8", errors="replace").replace("\r\n", "\n")
    if check and p.returncode:
        raise RuntimeError(f"docker {args[0]} exited {p.returncode}: {p.stdout[-500:]}")
    return p


@contextmanager
def isolated(image, entry, *args, tty=False):
    name = "orionis-docs-services-" + uuid4().hex[:12]
    options = ["--tty"] if tty else []
    docker(
        "run",
        "--detach",
        "--name",
        name,
        "--hostname",
        "orionis-docs",
        "--add-host",
        "orionis-docs:127.0.0.1",
        "--add-host",
        "app.example.com:127.0.0.1",
        "--network",
        "none",
        "--cgroupns",
        "private",
        "--env",
        "container=docker",
        "--env",
        "NO_PROXY=*",
        "--tmpfs",
        "/run",
        "--tmpfs",
        "/run/lock",
        "--tmpfs",
        "/tmp",
        *options,
        "--entrypoint",
        entry,
        image,
        *args,
    )
    try:
        cfg = json.loads(docker("inspect", name).stdout)[0]
        assert not cfg["HostConfig"]["Privileged"] and not cfg["HostConfig"]["CapAdd"]
        assert not cfg["HostConfig"]["Binds"] and all(
            m["Type"] == "tmpfs" for m in cfg["Mounts"]
        )
        assert cfg["HostConfig"]["NetworkMode"] == "none"
        yield name
    finally:
        docker("rm", "--force", name)


def probe_init(image):
    with isolated(
        image,
        "/lib/systemd/systemd",
        "--log-target=console",
        "--unit=multi-user.target",
        tty=True,
    ) as name:
        for _ in range(25):
            status = json.loads(docker("inspect", name).stdout)[0]["State"]
            if not status["Running"]:
                log = re.sub(r"\x1b\[[0-9;]*m", "", docker("logs", name).stdout)
                error = next(
                    (
                        s
                        for s in log.splitlines()
                        if "Failed to create /init.scope" in s
                    ),
                    None,
                )
                if not error:
                    raise RuntimeError(
                        f"systemd exited {status['ExitCode']} without the expected diagnostic: {log[-450:]}"
                    )
                return f"systemd como PID 1 terminó con {status['ExitCode']}: {error}."
            time.sleep(0.2)
        raise RuntimeError(
            "El PID 1 siguió activo. En este entorno debe comprobarse el despliegue bajo el gestor disponible."
        )


def exercise(locale, image, init_error, prior):
    blocks = {b.ordinal: b for b in page_blocks(locale + "/deployment/linux")}
    with isolated(image, "sleep", "600") as name:

        def shell(script, check=True):
            return docker("exec", "-i", name, "sh", "-eu", stdin=script, check=check)

        def put(path, text):
            docker(
                "exec", "-i", name, "sh", "-ec", 'cat > "$1"', "sh", path, stdin=text
            )

        shell(
            "groupadd --system orionis\nuseradd --system --gid orionis orionis\nuseradd -m auditadmin\n"
            "install -d -m 0750 -o orionis -g orionis /srv/orionis-app\nmkdir -p /run/secrets /run/systemd/journal /run/log/journal\n"
            "printf '%s\\n' 'auditadmin ALL=(ALL:ALL) NOPASSWD: ALL' >/etc/sudoers.d/auditadmin\n"
            "chmod 0440 /etc/sudoers.d/auditadmin\nvisudo -c >/dev/null\nsystemd-machine-id-setup"
        )
        put("/run/secrets/orionis-app.env", "AUDIT_BEFORE=yes\n")
        put(
            "/usr/local/bin/audit-editor",
            '#!/bin/sh\nset -eu\ntest "$1" != /srv/orionis-app/.env\ngrep -qx AUDIT_BEFORE=yes "$1"\nprintf "%s\\n" AUDIT_AFTER=edited >> "$1"\n',
        )
        shell("chmod 0755 /usr/local/bin/audit-editor")
        docker(
            "exec",
            "-i",
            "--user",
            "auditadmin",
            "--env",
            "SUDO_EDITOR=/usr/local/bin/audit-editor",
            name,
            "sh",
            "-eu",
            stdin=blocks[5].code,
        )
        assert (
            shell("cat /srv/orionis-app/.env").stdout
            == "AUDIT_BEFORE=yes\nAUDIT_AFTER=edited\n"
        )
        assert (
            shell("stat -c %U:%G:%a /srv/orionis-app/.env").stdout.strip()
            == "root:orionis:640"
        )
        shell(
            "sudo -u orionis test -r /srv/orionis-app/.env\n! sudo -u orionis test -w /srv/orionis-app/.env"
        )
        rows = [
            blocks[5].result(
                "ejecutado",
                "Un administrador de ensayo ejecutó install y sudoedit. SUDO_EDITOR modificó la copia temporal, se conservó la línea inicial y .env persistió con ambas líneas, root:orionis y 0640. El usuario orionis pudo leer el archivo y no pudo escribirlo.",
            )
        ]

        put("/etc/systemd/system/orionis-app.service", blocks[9].code)
        put("/etc/nginx/sites-available/orionis-app", blocks[12].code)
        shell(
            "mkdir -p /etc/nginx/tls\nopenssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=app.example.com "
            "-addext subjectAltName=DNS:app.example.com -keyout /run/secrets/privkey.pem -out /run/secrets/fullchain.pem >/dev/null 2>&1\n"
            + blocks[11].code
            + "\ncp /run/secrets/fullchain.pem /usr/local/share/ca-certificates/orionis-qa.crt\nupdate-ca-certificates >/dev/null"
        )
        shell("\n".join(blocks[13].code.splitlines()[:2]) + "\nnginx")
        uri = "/orionis-audit-" + locale
        result = shell(
            f"curl -sS -o /dev/null -w '%{{http_code}}' https://app.example.com{uri}"
        )
        assert result.stdout == "502", result.stdout
        docker("exec", "-d", name, "/lib/systemd/systemd-journald")
        shell(
            "for n in 1 2 3 4 5; do test ! -S /run/systemd/journal/socket || break; sleep .2; done\ntest -S /run/systemd/journal/socket"
        )
        marker = "orionis-qa-" + locale + "-upstream-502"
        shell(
            f"printf '%s\\n' MESSAGE={marker} OBJECT_SYSTEMD_UNIT=orionis-app.service SYSLOG_IDENTIFIER=orionis-audit | logger --journald\n"
            "printf '%s\\n' MESSAGE=unrelated-audit OBJECT_SYSTEMD_UNIT=other.service SYSLOG_IDENTIFIER=orionis-audit | logger --journald"
        )
        journal, tail, *operations = blocks[14].code.strip().splitlines()
        for _ in range(15):
            out = shell(journal).stdout
            if marker in out:
                break
            time.sleep(0.15)
        assert marker in out and "unrelated-audit" not in out, out
        error_log = shell(tail).stdout
        assert "connect() failed" in error_log and uri in error_log, error_log[-400:]

        for n in (10, 13, 14):
            controls = [
                line
                for line in blocks[n].code.splitlines()
                if line.startswith("sudo systemctl")
            ]
            for cmd in controls:
                p = shell(cmd, False)
                assert p.returncode and (
                    "not been booted with systemd" in p.stdout
                    or "Failed to connect to bus" in p.stdout
                ), (cmd, p.stdout)
        node = "require('http').createServer((q,r)=>{if(q.url!='/up'||q.headers.host!='app.example.com')r.statusCode=400;r.end('local-backend')}).listen(8000,'127.0.0.1')"
        docker("exec", "-d", name, "node", "-e", node)
        for _ in range(25):
            if (
                shell(
                    "curl -fsS -H 'Host: app.example.com' http://127.0.0.1:8000/up",
                    False,
                ).returncode
                == 0
            ):
                break
            time.sleep(0.15)
        for n in (10, 13):
            response = shell(blocks[n].code.strip().splitlines()[-1])
            assert response.stdout.count("local-backend") == 1, response.stdout[-400:]
        rows.extend(
            [
                blocks[10].result(
                    "parcial",
                    prior[locale, 10]["evidencia"]
                    + " En este ensayo el curl literal recibió la respuesta del backend HTTP de control en loopback.",
                    init_error
                    + " daemon-reload, enable --now y status devolvieron error de conexión al gestor. Falta comprobar el servicio Granian bajo systemd.",
                ),
                blocks[13].result(
                    "parcial",
                    "El enlace del vhost se creó, nginx -t pasó y el curl literal recibió por TLS la respuesta del backend HTTP de control. El certificado de ensayo y app.example.com fueron locales.",
                    init_error
                    + " enable --now y reload de nginx devolvieron error de conexión al gestor; Nginx se arrancó directamente.",
                ),
                blocks[14].result(
                    "parcial",
                    "journalctl -u orionis-app devolvió el evento de ensayo etiquetado para esa unidad en un journal real y excluyó la unidad de control. tail encontró en error.log el fallo de conexión que produjo el GET local con upstream detenido (502).",
                    init_error
                    + " restart, stop y start devolvieron error de conexión al gestor. El evento se escribió con logger --journald; queda pendiente observar Granian bajo la unidad real.",
                ),
            ]
        )
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--image",
        help="Existing Debian test image with the same packages as DOCKERFILE",
    )
    args = parser.parse_args()
    image = args.image or "orionis-docs-services:" + uuid4().hex[:12]
    if not args.image:
        docker("build", "-q", "-t", image, "-", stdin=DOCKERFILE, timeout=280)
    try:
        error = probe_init(image)
        prior = {
            (r["página"].split("/")[0], int(r["ordinal"])): r
            for r in read(HERE / "linux.tsv")
        }
        rows = [
            r for locale in ("en", "es") for r in exercise(locale, image, error, prior)
        ]
        save(HERE / "linux_servicios.tsv", rows)
        print(error, len(rows), "bloques.")
    finally:
        if not args.image:
            docker("image", "rm", image)
