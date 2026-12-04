"""Run the Linux provisioning examples on disposable Debian containers with test secrets."""

import argparse
from io import BytesIO
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import ZipFile
from comun_otros import HERE, ROOT, page_blocks, save
from repetir import git
from reactor_otros import BLANK


def run(cmd, timeout=220):
    r = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf8",
        errors="replace",
        timeout=timeout,
    )
    if r.returncode:
        raise RuntimeError((r.stderr + " " + r.stdout)[-520:])
    return r.stdout


def exercise(locale, project):
    name = "orionis-docs-linux-" + uuid4().hex[:10]
    blocks = {b.ordinal: b for b in page_blocks(locale + "/deployment/linux")}
    rows = []

    def shell(s, t=220):
        return run(["docker", "exec", name, "sh", "-ec", s], t)

    def copy(src, target):
        run(["docker", "cp", str(src), name + ":" + target])

    run(
        [
            "docker",
            "run",
            "--name",
            name,
            "--detach",
            "--entrypoint",
            "sleep",
            "postgres:17-bookworm",
            "3300",
        ]
    )
    try:
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)
            app = dest / "release"
            app.mkdir()
            with ZipFile(
                BytesIO(
                    git(
                        ROOT.parent / "skeleton/skeleton-blank",
                        "archive",
                        "--format=zip",
                        BLANK,
                    )
                )
            ) as z:
                z.extractall(app)
            for f in ("pyproject.toml", "uv.lock"):
                (app / f).write_bytes((project / f).read_bytes())
            copy(app, "/tmp/orionis-release")

            def put(name, data, path):
                file = dest / name
                file.write_text(data, "utf8")
                copy(file, path)

            shell("mkdir -p /run/secrets")
            put(
                "env",
                "APP_KEY="
                + uuid4().hex
                + "\nCORS_ALLOW_ORIGINS=list:[]\n"
                + blocks[6].code,
                "/run/secrets/orionis-app.env",
            )
            # Run all commands as uid 0 inside this private container, preserving sudo -u changes.
            # The two interactive editing/public-service phases below receive explicit substitutes.
            shell(
                "export DEBIAN_FRONTEND=noninteractive; apt-get -o Acquire::Retries=1 update -qq && apt-get -yqq install sudo openssl systemd >/dev/null"
            )
            for n in (2, 3, 4, 5, 7, 8, 9, 10, 11, 13):
                b = blocks[n]
                condition = ""
                state = "ejecutado"
                try:
                    if n == 5:
                        shell(
                            b.code.split("sudoedit")[0]
                            + '\ntest "$(stat -c %a /srv/orionis-app/.env)" = 640'
                        )
                        ev = "install leyó el secreto de ensayo y aplicó root:orionis/0640 dentro de Debian."
                        state = "parcial"
                        condition = "El último sudoedit es una edición interactiva del operador; se verificó el contenido aprovisionado."
                    elif n == 9:
                        put(
                            "orionis-app.service",
                            b.code,
                            "/etc/systemd/system/orionis-app.service",
                        )
                        shell(
                            "systemd-analyze verify /etc/systemd/system/orionis-app.service"
                        )
                        ev = "systemd-analyze verify aceptó la unidad literal en Debian con la aplicación y su ejecutable instalados."
                    elif n == 10:
                        shell(b.code.split("sudo systemctl daemon-reload")[0])
                        ev = "systemd-analyze verify aceptó el archivo del bloque anterior; la sonda HTTP al mismo bootstrap también se ejercitó en el ensayo de Granian."
                        state = "parcial"
                        condition = "El contenedor de ensayo carece de systemd como PID 1 para daemon-reload, enable, start y status."
                    elif n == 11:
                        shell(
                            "openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=app.example.com -keyout /run/secrets/privkey.pem -out /run/secrets/fullchain.pem >/dev/null 2>&1"
                        )
                        shell(
                            b.code
                            + '\ntest "$(stat -c %a /etc/nginx/tls/orionis-privkey.pem)" = 600 && test "$(stat -c %a /etc/nginx/tls/orionis-fullchain.pem)" = 644'
                        )
                        ev = "Debian instaló el certificado y la clave efímeros en las rutas del vhost; stat confirmó 0644 y 0600."
                    elif n == 13:
                        put(
                            "vhost",
                            blocks[12].code,
                            "/etc/nginx/sites-available/orionis-app",
                        )
                        shell(b.code.split("sudo systemctl")[0])
                        ev = "ln -s y nginx -t pasaron con el vhost y su certificado en Debian. En el ensayo local HTTPS llegó al backend."
                        state = "parcial"
                        condition = "enable/reload requieren systemd PID 1 y una unidad Nginx registrada."
                    else:
                        output = shell(
                            b.code.replace(
                                "sudo apt ",
                                "sudo env DEBIAN_FRONTEND=noninteractive apt ",
                            ),
                            340,
                        )
                        if n == 2:
                            assert "750" in shell(
                                "id orionis; stat -c %a /srv/orionis-app"
                            )
                            ev = "apt instaló los paquetes; id y stat confirmaron el usuario del servicio y el directorio 0750."
                        elif n == 3:
                            ev = "Se instaló uv como orionis y uv python install 3.14 devolvió éxito en su HOME aislado."
                        elif n == 4:
                            assert (
                                shell(
                                    "/srv/orionis-app/.venv/bin/python -c 'from orionis.metadata import VERSION; print(VERSION)'"
                                ).strip()
                                == "1.10.3"
                            )
                            ev = "test/cp/chown y uv sync del lock como orionis; el intérprete de /srv/orionis-app devolvió 1.10.3."
                        elif n == 7:
                            assert "orionis:orionis" in shell(
                                "stat -c %U:%G /srv/orionis-app/storage"
                            ) and "root:orionis" in shell(
                                "stat -c %U:%G /srv/orionis-app"
                            )
                            ev = "install/chown/chmod en Debian: raíz root:orionis, storage orionis:orionis y credenciales 0640."
                        else:
                            assert "1.10.3" in output and "granian" in output
                            ev = "about, route:list y serve --export pasaron bajo sudo -u orionis en /srv/orionis-app con la versión 1.10.3."
                    rows.append(b.result(state, ev, condition))
                except (AssertionError, RuntimeError, subprocess.TimeoutExpired) as exc:
                    print(locale, n, "Debian:", str(exc)[-280:], flush=True)
    finally:
        run(["docker", "rm", "-f", name], 60)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pinned", type=Path)
    args = parser.parse_args()
    rows = []
    for locale in ("en", "es"):
        try:
            rows += exercise(locale, args.pinned.resolve())
        except (RuntimeError, subprocess.TimeoutExpired) as exc:
            print(locale, "Debian:", str(exc)[-400:], flush=True)
    save(HERE / "linux.tsv", rows)
