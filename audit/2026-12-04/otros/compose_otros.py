"""Exercise each localized Compose project using private image names, ports and local TLS."""

from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import ZipFile
from comun_otros import HERE, ROOT, page_blocks, save
from repetir import git
from reactor_otros import BLANK


def main():
    project = Path(sys.argv[1]).resolve()  # prepared pinned application with lock
    assert "orionis==1.10.3" in (project / "pyproject.toml").read_text("utf8")
    archive = git(
        ROOT.parent / "skeleton/skeleton-blank", "archive", "--format=zip", BLANK
    )
    rows = []
    for locale in ("en", "es"):
        blocks = {b.ordinal: b for b in page_blocks(locale + "/deployment/docker")}
        with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            base = Path(tmp)
            name = "orionisdocs" + uuid4().hex[:12]
            with ZipFile(BytesIO(archive)) as z:
                z.extractall(base)
            for file in ("pyproject.toml", "uv.lock"):
                (base / file).write_bytes((project / file).read_bytes())
            (base / "Dockerfile").write_text(blocks[3].code, "utf8")
            (base / ".dockerignore").write_text(blocks[4].code, "utf8")
            (base / ".runtime.env").write_text(
                blocks[5].code.replace(
                    "REPLACE_WITH_YOUR_EXISTING_APPLICATION_KEY", uuid4().hex
                ),
                "utf8",
            )
            (base / "compose.yaml").write_text(blocks[6].code, "utf8")
            (base / "Caddyfile").write_text(
                blocks[7].code.replace(
                    "app.example.com {", "app.example.com {\n    tls internal"
                ),
                "utf8",
            )
            # Bind only ephemeral loopback ports, use an isolated image name and unique /24.
            subnet = "172.30." + str(100 + int(name[-2:], 16) % 145)
            text = (
                blocks[6]
                .code.replace("orionis-app:production", name + ":audit")
                .replace('"80:80"', '"127.0.0.1::80"')
                .replace('"443:443"', '"127.0.0.1::443"')
                .replace("172.30.50.", subnet + ".")
            )
            (base / "audit.yaml").write_text(text, "utf8")
            envfile = base / ".runtime.env"
            envfile.write_text(
                envfile.read_text("utf8").replace("172.30.50.", subnet + "."), "utf8"
            )

            def run(argv, timeout=120):
                try:
                    p = subprocess.run(
                        argv,
                        cwd=base,
                        capture_output=True,
                        encoding="utf8",
                        errors="replace",
                        timeout=timeout,
                    )
                    return p.returncode, p.stdout, p.stderr
                except subprocess.TimeoutExpired:
                    return 124, "", f"Tiempo agotado tras {timeout} s"

            compose = ["docker", "compose", "-p", name, "-f", "audit.yaml"]

            def test(args):
                rc, out, err = run(args)
                if rc:
                    raise RuntimeError((err or out)[-550:])
                return out.strip()

            versions = (
                test(["docker", "version", "--format", "{{.Server.Version}}"])
                + " / "
                + test(["docker", "compose", "version", "--short"])
            )
            rows.append(
                blocks[2].result(
                    "ejecutado",
                    "Motor Docker y cliente Compose respondieron: " + versions,
                )
            )
            test(
                [
                    "docker",
                    "compose",
                    "-p",
                    name,
                    "-f",
                    "compose.yaml",
                    "config",
                    "--quiet",
                ]
            )
            effective = json.loads(test(compose + ["config", "--format", "json"]))
            assert (
                set(effective["services"]) == {"app", "proxy"}
                and effective["services"]["app"]["healthcheck"]["test"][0] == "CMD"
            )
            rows.append(
                blocks[6].result(
                    "ejecutado",
                    "docker compose config --quiet aceptó el YAML literal, env_file raw, volúmenes, red y healthcheck.",
                )
            )
            built = False
            try:
                rc, out, err = run(compose + ["build", "app"], timeout=450)
                if rc:
                    raise RuntimeError(
                        "Compose build: "
                        + " ".join((err or out).splitlines()[-8:])[-520:]
                    )
                built = True
                edition = test(
                    compose
                    + [
                        "run",
                        "--rm",
                        "--no-deps",
                        "app",
                        "python",
                        "-c",
                        "from orionis.metadata import VERSION; print(VERSION)",
                    ]
                )
                assert edition.endswith("1.10.3"), edition
                rows.append(
                    blocks[3].result(
                        "ejecutado",
                        "Compose construyó las tres etapas del Dockerfile literal y el Python de la imagen devolvió 1.10.3.",
                    )
                )
                for n in (8, 9, 10):
                    commands = [
                        line
                        for line in blocks[n].code.splitlines()
                        if line.startswith("docker compose ")
                    ]
                    completed = []
                    for line in commands:
                        args = line.removeprefix("docker compose ").split()
                        if args == ["build", "app"] and n == 8:
                            completed.append("build app")
                            continue
                        test(compose + args)
                        completed.append(" ".join(args))
                    rows.append(
                        blocks[n].result(
                            "ejecutado",
                            "Compose con nombre y puertos de ensayo, certificado local: "
                            + ", ".join(completed),
                        )
                    )
            except (RuntimeError, AssertionError) as exc:
                for n in (3, 8, 9, 10):
                    if any(
                        r["página"] == blocks[n].page and int(r["ordinal"]) == n
                        for r in rows
                    ):
                        continue
                    state = "parcial" if n == 8 or (n == 3 and built) else "bloqueado"
                    rows.append(
                        blocks[n].result(
                            state,
                            "Se invocó Compose en un proyecto aislado con el Dockerfile de la guía y dependencias fijadas a 1.10.3; se validó la configuración.",
                            str(exc)[:770],
                        )
                    )
            finally:
                run(compose + ["down", "--volumes", "--remove-orphans"], 100)
                if built:
                    run(["docker", "image", "rm", name + ":audit"], 30)
        print(
            locale,
            [
                (r["ordinal"], r["estado"], r["condición"][:140])
                for r in rows
                if r["página"].startswith(locale + "/")
            ],
            flush=True,
        )
    save(HERE / "compose.tsv", rows)


if __name__ == "__main__":
    main()
