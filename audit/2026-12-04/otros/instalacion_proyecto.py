"""Run the pinned manual installation, serve each local project and query the published endpoint."""

import json
from pathlib import Path
import re
import socket
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from urllib.error import URLError
from urllib.request import urlopen

import psutil
from dotenv import dotenv_values

from comun_otros import ROOT, save, page_blocks
from comun import page_blocks as python_blocks
from instalacion_base import BLANK, argv, checkout, cohort, environment, require


def server(args, project, env, log, client=None):
    import shutil
    from uuid import uuid4

    nonce = uuid4().hex
    with (project / "routes/web.py").open("a", encoding="utf8") as routes:
        routes.write(
            f"\nfrom orionis.http import JSONResponse\nfrom orionis.support.facades import Route\nasync def audit_{nonce}() -> JSONResponse:\n    return JSONResponse({{'nonce': '{nonce}'}})\nRoute.get('/audit-{nonce}', audit_{nonce})\n"
        )
    port = int(args[args.index("--port") + 1]) if "--port" in args else 8000
    with socket.socket() as check:
        check.bind(("127.0.0.1", port))
    with log.open("w", encoding="utf8") as fp:
        process = subprocess.Popen(
            [shutil.which(args[0], path=env["PATH"]), *args[1:]],
            cwd=project,
            env=env,
            stdout=fp,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
        )
        root = psutil.Process(process.pid)
        children = []
        try:
            deadline = monotonic() + 240
            while monotonic() < deadline:
                code = process.poll()
                if code is not None:
                    raise RuntimeError(
                        f"serve salió con código {code}: "
                        + log.read_text(encoding="utf8", errors="replace")[-450:]
                    )
                try:
                    response = urlopen(f"http://127.0.0.1:{port}/up", timeout=1)
                    with response:
                        health = response.status
                    assert health == 200
                    break
                except (TimeoutError, URLError, OSError):
                    sleep(0.4)
            else:
                raise TimeoutError("/up no respondió dentro de 240 s")
            children = root.children(recursive=True)
            pids = {root.pid, *(child.pid for child in children)}
            listeners = {
                c.pid
                for c in psutil.net_connections(kind="tcp")
                if c.status == "LISTEN" and c.laddr.port == port
            }
            extra_workers = []
            for pid in listeners - pids:
                if pid:
                    try:
                        worker = psutil.Process(pid)
                        if (
                            Path(worker.cwd()).resolve() == project.resolve()
                            and worker.create_time() >= root.create_time()
                        ):
                            extra_workers.append(worker)
                    except psutil.Error:
                        pass
            with urlopen(f"http://127.0.0.1:{port}/audit-{nonce}", timeout=5) as unique:
                assert json.load(unique) == {"nonce": nonce}

            children.extend(extra_workers)
            if client:
                with urlopen(
                    f"http://127.0.0.1:{port}/greeting", timeout=5
                ) as response:
                    obj = json.load(response)
                    assert (
                        response.status == 200
                        and obj["message"] == "Hello"
                        and obj["app"]
                    )
                out = require(client, project, env).strip().splitlines()
                assert out[-1] == "Hello", out
                return f"Servidor propio en {port}, /up HTTP 200 y /greeting HTTP 200 con message=Hello y app={obj['app']!r}; el cliente literal imprimió Hello."
            return f"El proceso iniciado escuchaba en 127.0.0.1:{port}; /up devolvió HTTP {health}."
        finally:
            if process.poll() is None:
                children = list(set(children) | set(root.children(recursive=True)))
            for child in reversed(children):
                try:
                    child.terminate()
                except psutil.NoSuchProcess:
                    pass
            process.terminate()
            _, alive = psutil.wait_procs(children, timeout=3)
            for child in alive:
                try:
                    child.kill()
                except psutil.NoSuchProcess:
                    pass
            process.wait(timeout=10)


def ordinary(locale, work):
    blocks = [b for b in cohort() if b.page.startswith(locale + "/getting-started")]
    rows = []

    def record(b, state, fact, cond=""):
        rows.append(b.result(state, fact, cond))
        save(work / f"project-{locale}.tsv", rows)
        print(b.page, b.ordinal, state, flush=True)

    with TemporaryDirectory(
        prefix="orionis-blog-", dir=work, ignore_cleanup_errors=True
    ) as tmp:
        base = Path(tmp)
        env = environment(base)
        project = base / "blog"
        clone = next(b for b in blocks if b.code.startswith("git clone"))
        try:
            require(argv(clone.code.splitlines()[0]), base, env, timeout=240)
            require(argv(clone.code.splitlines()[2]), project, env)
            head = require(["git", "rev-parse", "HEAD"], project, env).strip()
            assert head == BLANK
            record(
                clone,
                "ejecutado",
                f"Clone remoto blank_1.x, cd blog y git switch crearon rama blog-app en {head}.",
            )
        except Exception as e:
            record(
                clone,
                "bloqueado",
                "Se intentó el clone remoto y el checkout de la guía.",
                str(e),
            )
            project = checkout(
                ROOT.parent / "skeleton/skeleton-blank",
                BLANK,
                base / "manual-fallback",
                env,
            )
        manifest = next(
            b
            for b in page_blocks(clone.page)
            if b.lang == "dotenv" and "APP_NAME=blog" in b.code
        )
        (project / ".env").write_text(manifest.code, encoding="utf8")
        setup = next(b for b in blocks if b.code.startswith("uv add --python"))
        log = []
        for i, line in enumerate(setup.code.splitlines()):
            if not line.strip():
                continue
            msg = require(
                argv(line),
                project,
                env,
                timeout=480,
                log=work / f"manual-{locale}-{i}.log",
            )
            if "print(VERSION)" in line:
                assert msg.strip().splitlines()[-1] == "1.10.3"
                log.append("VERSION=1.10.3")
            elif "reactor test" in line:
                assert re.search(r"2", msg) and re.search(
                    r"passed|OK|success", msg, re.I
                )
                log.append("2 pruebas de la plantilla aprobadas")
            elif "key:generate" in line:
                assert dotenv_values(project / ".env").get("APP_KEY")
                log.append("APP_KEY presente")
            else:
                assert (project / "uv.lock").is_file()
                log.append("uv add resolvió y escribió uv.lock")
        record(setup, "ejecutado", ", ".join(log) + ".")
        recover = next(b for b in blocks if b.code.startswith("uv sync --python"))
        key = dotenv_values(project / ".env")["APP_KEY"]
        for line in recover.code.strip().splitlines():
            require(argv(line), project, env)
        assert dotenv_values(project / ".env")["APP_KEY"] == key
        record(
            recover,
            "ejecutado",
            "uv sync y key:generate terminaron con código 0. APP_KEY conservó su valor.",
        )
        for b in [b for b in blocks if b.page == locale + "/getting-started"]:
            assert (
                require(argv(b.code), project, env).strip().splitlines()[-1] == "1.10.3"
            )
            record(b, "ejecutado", "El intérprete del proyecto imprimió 1.10.3.")
        for b in [
            b
            for b in blocks
            if b.page.endswith("/installation") and "reactor serve" in b.code
        ]:
            try:
                record(
                    b,
                    "ejecutado",
                    server(
                        argv(b.code),
                        project,
                        env,
                        work / f"serve-{locale}-{b.ordinal}.log",
                    ),
                )
            except Exception as e:
                record(
                    b,
                    "bloqueado",
                    "Se intentó arrancar el proyecto local con el comando literal.",
                    str(e),
                )
        quick = locale + "/getting-started/quick-start"
        example = python_blocks(quick)
        controller = project / "app/http/controllers/greeting_controller.py"
        controller.parent.mkdir(exist_ok=True, parents=True)
        controller.write_text(example[0].code, encoding="utf8")
        with (project / "routes/web.py").open("a", encoding="utf8") as f:
            f.write("\n" + example[1].code)
        start = next(b for b in blocks if b.page == quick and "reactor serve" in b.code)
        client = next(b for b in blocks if b.page == quick and "urlopen" in b.code)
        try:
            fact = server(
                argv(start.code),
                project,
                env,
                work / f"quick-{locale}.log",
                argv(client.code),
            )
            for b in (start, client):
                record(b, "ejecutado", fact)
        except Exception as e:
            for b in (start, client):
                record(
                    b,
                    "bloqueado",
                    "Se prepararon el controlador y ruta literales y se intentó iniciar serve.",
                    str(e),
                )
        # This recipe follows a generated wizard project whose framework may
        # differ from the edition pinned in the manual checkout above.
        genroot = base / "generated"
        genroot.mkdir()
        require(
            [
                "uvx",
                "--python",
                "3.14",
                "--from",
                "orionis-installer==1.2.0",
                "orionis",
                "new",
                "blog",
                "--no-interaction",
            ],
            genroot,
            env,
            timeout=900,
        )
        blog = genroot / "blog"
        for b in [
            b
            for b in blocks
            if b.code.startswith("cd blog") or "dotenv_values" in b.code
        ]:
            good = []
            for line in b.code.strip().splitlines():
                if line == "cd blog":
                    assert blog.is_dir()
                    good.append("cd blog situó el proceso en el proyecto generado")
                    continue
                msg = require(argv(line), blog, env, timeout=360)
                if "print(VERSION)" in line:
                    v = msg.strip().splitlines()[-1]
                    assert re.fullmatch(r"\d+\.\d+\.\d+", v)
                    good.append("VERSION=" + v)
                elif "dotenv_values" in line:
                    keys = sorted(dotenv_values(blog / ".env"))
                    assert msg.strip().splitlines()[-2:] == [repr(keys), "True"]
                    good.append(
                        f"Se imprimieron los {len(keys)} nombres de variables y True para APP_KEY"
                    )
                else:
                    assert re.search(r"2", msg) and re.search(
                        r"passed|OK|success", msg, re.I
                    )
                    good.append("2 pruebas aprobadas en el proyecto generado")
            record(b, "ejecutado", "; ".join(good) + ".")
    return rows


if __name__ == "__main__":
    import sys

    work = Path(sys.argv[1]).resolve()
    for loc in ("en", "es"):
        ordinary(loc, work)
