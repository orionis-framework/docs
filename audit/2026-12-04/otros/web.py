"""Reproducir los 754 ejemplos web no Python en proyectos desechables del tag."""

import argparse
import asyncio
from collections import Counter
from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

import httpx
from comun_otros import HERE, read, save
from repetir import check_origin
from web_proyecto import prepare, slug
from web_plantillas import verify_template


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextmanager
def server():
    port = free_port()
    addr = f"http://127.0.0.1:{port}"
    path = Path("granian.log")
    with path.open("w", encoding="utf8") as log:
        proc = subprocess.Popen(
            [
                sys.executable,
                "-B",
                "-m",
                "granian",
                "--interface",
                "asgi",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--workers",
                "1",
                "bootstrap.app:app",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            for _ in range(220):
                if proc.poll() is not None:
                    raise RuntimeError(path.read_text("utf8")[-3500:])
                try:
                    if (
                        httpx.get(
                            addr + "/up", timeout=0.8, trust_env=False
                        ).status_code
                        == 200
                    ):
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.15)
            else:
                raise TimeoutError(path.read_text("utf8")[-2700:])
            yield addr
        finally:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill.exe", "/PID", str(proc.pid), "/T", "/F"],
                    capture_output=True,
                )
            else:
                proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


async def exercise(locale, groups, target):
    blocks = prepare(locale)
    retry = os.environ.get("ORIONIS_DOCS_RETRY")
    if retry:
        chosen = {
            (r["página"], int(r["ordinal"]))
            for r in read(Path(retry))
            if r["estado"] in {"parcial", "bloqueado"}
        }
        blocks = [b for b in blocks if (b.page, b.ordinal) in chosen]
    rows = []
    with server() as origin:
        async with httpx.AsyncClient(
            base_url=origin, timeout=25, trust_env=False
        ) as client:
            for b in blocks:
                group = group_for(b)
                if group not in groups or group in {"client", "shell", "curl"}:
                    continue
                try:
                    if group == "templates":
                        route = f"{slug(b).replace('/', '_')}/{b.ordinal}"
                        row = verify_template(
                            b, await client.get("/docs/template/" + route)
                        )
                        if slug(b) in (
                            "authentication/authorization",
                            "authentication/policies",
                        ):
                            authenticated = await client.get(
                                "/docs/private/" + route,
                                headers={
                                    "Authorization": "Bearer "
                                    + Path("policy-token.txt").read_text("utf8")
                                },
                            )
                            link = (
                                "/articles/new"
                                if slug(b).endswith("authorization")
                                else "/members/7/edit"
                            )
                            assert (
                                authenticated.status_code == 200
                                and link in authenticated.text
                            ), (authenticated.status_code, link)
                            row = b.result(
                                "ejecutado",
                                "La plantilla omitió el enlace como invitado y lo mostró con el token del usuario 7, sus permisos y su política. Enlace observado: "
                                + link
                                + ".",
                            )
                    elif group == "json":
                        from web_json import check

                        row = await check(b, client)
                except Exception as exc:
                    error = type(exc).__name__ + ": " + " ".join(str(exc).split())[:350]
                    row = b.result(
                        "parcial",
                        "Se intentó el escenario local del bloque con el proyecto 1.10.3.",
                        error,
                    )
                rows.append(row)
                if len(rows) % 15 == 0:
                    save(target, rows)
                if row["estado"] in {"parcial", "bloqueado"}:
                    print(b.page, b.ordinal, row["condición"], flush=True)
            if "shell" in groups or "curl" in groups:
                from web_shell import check as shell_check

                sem = asyncio.Semaphore(3)

                async def one(b):
                    async with sem:
                        try:
                            return await shell_check(b, client, origin)
                        except Exception as exc:
                            error = (
                                type(exc).__name__
                                + ": "
                                + " ".join(str(exc).split())[:350]
                            )
                            print(b.page, b.ordinal, error, flush=True)
                            return b.result(
                                "parcial",
                                "Se intentó ejecutar el comando local sobre el proyecto temporal.",
                                error,
                            )

                shell_groups = {"curl", "shell"} & set(groups)
                for pending in asyncio.as_completed(
                    [one(b) for b in blocks if group_for(b) in shell_groups]
                ):
                    rows.append(await pending)
                    save(target, rows)
        chromium_cases = [
            b
            for b in blocks
            if (group_for(b) == "client" and "client" in groups)
            or (
                slug(b) in {"realtime/chat", "realtime/streaming-and-sse"}
                and b.lang == "html"
                and "templates" in groups
            )
        ]
        save(target, rows)
        if chromium_cases:
            from web_cliente import browser_examples

            probed = browser_examples(chromium_cases, origin)
            keys = {(r["página"], int(r["ordinal"])) for r in probed}
            rows = [
                r for r in rows if (r["página"], int(r["ordinal"])) not in keys
            ] + probed
            for r in probed:
                if r["estado"] == "parcial":
                    print(r["página"], r["ordinal"], r["condición"], flush=True)
    save(target, rows)
    print(locale, Counter(r["estado"] for r in rows), flush=True)


def group_for(b):
    if b.lang in ("jinja", "html"):
        return "templates"
    if b.lang == "json":
        return "json"
    if b.lang in ("javascript", "typescript"):
        return "client"
    if b.code.lstrip().startswith("curl "):
        return "curl"
    return "shell"


def main(repo, groups, output, retry=None):
    core = check_origin(repo.resolve())
    rows = []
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
            "PROGRAMFILES",
        }
    }
    node = Path(env.get("LOCALAPPDATA", "")) / "nvm/v22.22.1"
    if node.is_dir():
        env["PATH"] = str(node) + os.pathsep + env["PATH"]
    env.update(
        PYTHONPATH=os.pathsep.join((str(HERE), str(core))),
        PYTHONUTF8="1",
        PYTHONDONTWRITEBYTECODE="1",
    )
    if retry:
        env["ORIONIS_DOCS_RETRY"] = str(retry.resolve())
    required_locales = (
        {
            r["página"].split("/")[0]
            for r in read(retry)
            if r["estado"] in {"parcial", "bloqueado"}
        }
        if retry
        else {"en", "es"}
    )
    with TemporaryDirectory(prefix="orionis-otros-web-") as work:
        for locale in ("en", "es"):
            if locale not in required_locales:
                continue
            directory = Path(work) / locale
            directory.mkdir()
            env.update(
                DB_CONNECTION="sqlite",
                DB_DATABASE=str(directory / "checks.sqlite"),
                SESSION_DRIVER="memory",
                APP_KEY=secrets.token_hex(16),
                APP_CIPHER="AES-256-GCM",
                MAIL_MAILER="file",
            )
            target = output.with_suffix("." + locale + ".tsv")
            from web_procesos import run_child

            run_child(
                [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-B",
                    __file__,
                    "--locale",
                    locale,
                    "--groups",
                    ",".join(groups),
                    "--output",
                    target,
                ],
                env=env,
                cwd=directory,
            )
            rows.extend(read(target))
            save(output, rows)
            if "client" in groups or "templates" in groups:
                from web_cliente import close_owned_chromium

                close_owned_chromium(directory)
    save(output, rows)
    print(len(rows), Counter(r["estado"] for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, nargs="?")
    parser.add_argument("--groups", default="templates,json,client,shell")
    parser.add_argument("--locale", choices=("en", "es"))
    parser.add_argument(
        "--retry",
        type=Path,
        help="Repetir solo los parciales o bloqueados del TSV indicado",
    )
    parser.add_argument(
        "--output", default=HERE / "web.tsv", type=lambda p: Path(p).resolve()
    )
    a = parser.parse_args()
    groups = a.groups.split(",")
    if "shell" in groups and "curl" not in groups:
        groups.append("curl")
    if a.locale:
        asyncio.run(exercise(a.locale, groups, a.output))
    else:
        main(a.repo, groups, a.output, a.retry)
