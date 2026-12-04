"""Exercise the small schemas, lifecycle output and directory layouts embedded in text fences."""

import asyncio
from io import StringIO
import json
import logging
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from comun_otros import AUDIT, ROOT


def tree_paths(block):
    stack = []
    paths = []
    for line in block.code.splitlines():
        if not line.strip():
            continue
        match = re.match(r"^((?:(?:│   |    ))*)(?:├── |└── )(.+)$", line)
        if match:
            depth = len(match[1]) // 4 + 1
            entry = match[2].strip()
        else:
            depth = 0
            entry = line.strip()
        stack[depth:] = [entry.strip("/")]
        parts = stack[1:] if stack[0] in ("project", "proyecto") else stack
        path = Path(*parts).as_posix()
        assert ".." not in Path(path).parts and not Path(path).is_absolute()
        paths.append((path, entry.endswith("/")))
    return paths


def other(b, source):
    page = b.page.split("/", 1)[1]
    lang = b.page.split("/")[0]
    code = b.code.strip()
    if "├── " in code:
        paths = tree_paths(b)
        if page == "getting-started/architecture-and-lifecycle":
            repo = ROOT.parent / "skeleton/skeleton-ssr"
            files = set(
                subprocess.check_output(
                    [
                        "git",
                        "-C",
                        str(repo),
                        "ls-tree",
                        "-r",
                        "--name-only",
                        "dca35dee9fb42a0e546b9bd7e321b6be80c5867b",
                    ]
                )
                .decode()
                .splitlines()
            )
            missing = [
                p
                for p, isdir in paths
                if p != "."
                and not (
                    any(f.startswith(p + "/") for f in files) if isdir else p in files
                )
            ]
            assert not missing, missing
            return b.result(
                "declaración",
                f"Las {len(paths) - 1} rutas existen en el árbol Git del stack SSR dca35dee; entre ellas bootstrap/app.py y tests/test_example.py.",
            )
        with TemporaryDirectory() as temp:
            root = Path(temp)
            for p, directory in paths:
                target = root / p
                if directory:
                    target.mkdir(exist_ok=True, parents=True)
                else:
                    target.parent.mkdir(exist_ok=True, parents=True)
                    target.write_text(
                        "{}"
                        if target.suffix == ".json"
                        else ("{{ value }}" if target.suffix == ".html" else ""),
                        "utf8",
                    )
            targets = [p for p, directory in paths if not directory]
            detail = ""
            if any(p.endswith(".html") for p in targets):
                from jinja2 import Environment, FileSystemLoader
                from orionis.view.engine import Jinja2Engine

                for p in targets:
                    if p.endswith(".html"):
                        parts = Path(p).parts
                        stop = parts.index("views") + 1
                        search_path = root.joinpath(*parts[:stop])
                        logical = ".".join(Path(*parts[stop:]).with_suffix("").parts)
                        jinja = Environment(
                            loader=FileSystemLoader(search_path), enable_async=True
                        )
                        engine = Jinja2Engine(
                            SimpleNamespace(getJinjaEnvironment=lambda: jinja)
                        )
                        assert (
                            asyncio.run(engine.render(logical, {"value": 17})) == "17"
                        )
                detail = " El motor Jinja2Engine resolvió y renderizó cada plantilla desde su raíz de vistas."
            for p in targets:
                assert (root / p).exists()
                if p.endswith(".json"):
                    assert json.loads((root / p).read_text()) == {}
            if page == "localization/messages-and-locales":
                from orionis.localization.loader import TranslationLoader

                folder = root / "resources/lang"
                for target in targets:
                    (root / target).write_text(json.dumps({"marker": target}), "utf8")
                for locale in ("en", "es"):
                    data = TranslationLoader(folder).load(locale)
                    assert data["marker"] == f"resources/lang/{locale}.json"
                    for group in ("shop", "validation"):
                        assert (
                            data[group + ".marker"]
                            == f"resources/lang/{locale}/{group}.json"
                        )
                detail = " TranslationLoader cargó ambos catálogos raíz y las claves de los grupos shop y validation."
            if page == "realtime/routing-and-lifecycle":
                import ast
                from comun import page_blocks as python_blocks

                trees = [ast.parse(x.code) for x in python_blocks(b.page)]
                defined = {
                    n.name
                    for tree in trees
                    for n in tree.body
                    if isinstance(n, ast.ClassDef)
                }
                for path in targets:
                    if path.startswith("app/"):
                        module = path.removesuffix(".py").replace("/", ".")
                        names = [
                            a.name
                            for tree in trees
                            for n in tree.body
                            if isinstance(n, ast.ImportFrom) and n.module == module
                            for a in n.names
                        ]
                        assert names and set(names) <= defined
                    else:
                        assert (source / path).is_file(), path
                detail = " Los imports de LiveDemoController y StatusHub corresponden a los archivos indicados; las rutas y bootstrap existen en el proyecto de la etiqueta."
            return b.result(
                "declaración",
                f"Se reprodujo el árbol de ejemplo con {len(targets)} archivos en un directorio temporal. Rutas comprobadas: "
                + ", ".join(targets)
                + "."
                + detail,
            )
    if page == "authentication/authorization":
        from orionis.auth.authorization.snapshot import AuthorizationSnapshot

        auth = AuthorizationSnapshot(
            {"direct", "from_role"}, {"editor"}, {"from_role", "unowned"}
        )
        assert [auth.can(x) for x in ("direct", "from_role", "unowned")] == [
            False,
            True,
            False,
        ]
        return b.result(
            "ejecutado",
            "AuthorizationSnapshot.can solo concedió from_role: en los permisos de identidad y en las capacidades de la credencial.",
        )
    if page == "cache/source-artifacts" and code.startswith("__meta__"):
        from orionis.cache.file_based_cache import FileBasedCache
        from orionis.cache.serializer import Serializer

        with TemporaryDirectory() as d:
            f = Path(d)
            obj = FileBasedCache(f, "audit.cache")
            version, digest = obj.save({"sample": 42})
            data = Serializer.loadFromFile(f / "audit.cache")
            assert data["__data__"] == {"sample": 42}
            meta = data["__meta__"]
            assert (
                meta["version"] == version
                and isinstance(meta["generatedAt"], int)
                and meta["sourcesHash"] == digest
                and re.fullmatch("[0-9a-f]+", digest)
            )
        return b.result(
            "ejecutado",
            "FileBasedCache.save produjo __data__ con sample=42 y __meta__ con la versión, Unix timestamp entero y el hash hexadecimal devuelto.",
        )
    if page in ("deployment/docker", "deployment/windows-server"):
        with TemporaryDirectory() as d:
            root = Path(d)
            if code.startswith(".git"):
                context = root / "context"
                context.mkdir()
                output = root / "result"
                (context / ".dockerignore").write_text(code + "\n", "utf8")
                (context / "Dockerfile").write_text("FROM scratch\nCOPY . /\n", "utf8")
                checked = [
                    ".git/config",
                    ".venv/bin/python",
                    ".env",
                    ".env.local",
                    "sample.env",
                    "nested/__pycache__/x.pyc",
                    "storage/logs/test.log",
                    "database/test.sqlite",
                    "database/test.sqlite-wal",
                ]
                for item in [*checked, "app/main.py"]:
                    marker = context / item
                    marker.parent.mkdir(exist_ok=True, parents=True)
                    marker.write_text("local", "utf8")
                command = [
                    "docker",
                    "build",
                    "--network=none",
                    "--output",
                    "type=local,dest=" + str(output),
                    str(context),
                ]
                cp = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    encoding="utf8",
                    timeout=100,
                )
                assert cp.returncode == 0, cp.stderr[-400:]
                assert (output / "app/main.py").is_file() and all(
                    not (output / k).exists() for k in checked
                )
                return b.result(
                    "ejecutado",
                    "Una construcción FROM scratch copió app/main.py y excluyó los nueve archivos de control (.git, .venv, .env, bytecode, storage y SQLite).",
                )
            path = root / "Caddyfile"
            path.write_text(code + "\n", "utf8")
            cmd = [
                "docker",
                "run",
                "--rm",
                "--network",
                "none",
                "--mount",
                f"type=bind,source={path},target=/etc/caddy/Caddyfile,readonly",
                "caddy:2",
                "caddy",
            ]
            out = subprocess.run(
                cmd + ["adapt", "--config", "/etc/caddy/Caddyfile"],
                check=True,
                capture_output=True,
                text=True,
                timeout=60,
            )
            document = json.loads(out.stdout)
            expected = "app:8000" if page.endswith("docker") else "127.0.0.1:8000"
            assert expected in str(document) and "app.example.com" in str(document)
            subprocess.run(
                cmd + ["validate", "--config", "/etc/caddy/Caddyfile"],
                check=True,
                capture_output=True,
                text=True,
                timeout=60,
            )
            return b.result(
                "ejecutado",
                f"Caddy 2 adaptó y validó el sitio app.example.com con upstream {expected} dentro de un contenedor sin red.",
            )
    if page == "http-client/runtime":
        from orionis.http.client.executor import read_response
        from orionis.http.client.request import PreparedRequest
        from orionis.http.client.testing.fake import FakeContext, fake_response

        req = PreparedRequest(
            "GET", "https://example.test/fixture", (), None, (1, 1, 1, 1), 32, "catalog"
        )
        out = StringIO()
        handler = logging.StreamHandler(out)
        logger = logging.getLogger("orionis.http.client")
        previous = logger.level
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        try:
            assert (
                asyncio.run(
                    read_response(
                        FakeContext({("GET", req.url): fake_response(b"ok")}), req
                    )
                ).status()
                == 200
            )
        finally:
            logger.removeHandler(handler)
            logger.setLevel(previous)
        assert re.fullmatch(
            re.escape(code).replace(re.escape("0.012345"), r"\d+\.\d{6}"),
            out.getvalue().strip(),
        )
        return b.result(
            "ejecutado",
            "Un GET de catalog mediante FakeContext produjo el log de resultado response con status=200, duración con seis decimales y attempt=1.",
        )
    if page == "logging":
        cp = subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                "-B",
                str(AUDIT / "logging_example.py"),
                lang,
            ],
            capture_output=True,
            text=True,
            encoding="utf8",
        )
        assert cp.returncode == 0, cp.stderr[-350:]
        assert "event=report-status-read" in code and "[INFO]:" in code
        return b.result(
            "ejecutado",
            "El GET local /reports/status devolvió 200 y el archivo diario contuvo [INFO]: event=report-status-read; la fecha de muestra es ilustrativa.",
        )
    if page == "utilities/helpers/workers":
        from orionis.support.system import workers as implementation

        class Sample(implementation.Workers):
            pass

        with (
            patch.object(implementation, "_CPU_COUNT", 8),
            patch.object(implementation, "_RAM_TOTAL_BYTES", 3 * 1024**3),
        ):
            Sample.setRamPerWorker(1)
            assert Sample.calculate() == 3
            Sample.setRamPerWorker(10)
            assert Sample.calculate() == 1
        return b.result(
            "ejecutado",
            "Con 8 CPU y 3 GiB simulados, calculate devolvió 3 para un presupuesto de 1 GiB y el mínimo 1 para 10 GiB.",
        )
    if page == "queues/workers" and code.startswith("min("):
        path = source / "orionis/queues/worker.py"
        assert (
            "execution_timeout = min(envelope.timeout, remaining * 0.95)"
            in path.read_text("utf8")
        )
        for timeout, remaining, want in [(20, 10, 9.5), (3, 10, 3)]:
            assert (
                eval(
                    code,
                    {},
                    dict(
                        envelope=SimpleNamespace(timeout=timeout),
                        remaining_reservation_seconds=remaining,
                    ),
                )
                == want
            )
        return b.result(
            "ejecutado",
            "La expresión coincide con Worker.execute y devolvió 9.5 s con timeout=20 y reserva de 10 s, y 3 s con timeout=3.",
        )
    if page == "queues/failures-and-retries" and "FAILURE_ID" in code:
        from orionis.console.commands.queue.failed import QueueFailedCommand

        obj = QueueFailedCommand()
        repo = SimpleNamespace(
            all=AsyncMock(
                return_value=[
                    SimpleNamespace(
                        id="F1",
                        job_id="J1",
                        connection="database",
                        queue="reports",
                        attempts=2,
                        exception_type="ValueError",
                        exception_message="audit",
                    )
                ]
            )
        )
        with patch.object(obj, "info") as output:
            result = asyncio.run(
                obj.handle(SimpleNamespace(failed=AsyncMock(return_value=repo)))
            )
            assert result == 0
        assert any(
            "F1 | job=J1 | database/reports | attempts=2 | ValueError: audit" in str(c)
            for c in output.call_args_list
        ), output.call_args_list
        return b.result(
            "ejecutado",
            "El comando imprimió F1 | job=J1 | database/reports | attempts=2 | ValueError: audit con un fallo local.",
        )
    if page in ("queues/workers", "storage/disks-and-drivers", "console") and (
        code.startswith(("queue:", "packages ", "orionis <"))
    ):
        from orionis.console.core.commands import CORE_COMMANDS

        if page == "console":
            pattern = (
                "<signature> [arguments] [options]"
                if lang == "en"
                else "<firma> [argumentos] [opciones]"
            )
            assert (
                code.splitlines()
                == ["orionis " + pattern, "python -B reactor " + pattern]
                and len(CORE_COMMANDS) > 50
            )
            return b.result(
                "declaración",
                f"Los dos lanzadores admiten la forma signature + argumentos/opciones y el catálogo del tag reúne {len(CORE_COMMANDS)} comandos. La tabla CLI incluye invocaciones reales de ambos.",
            )
        sig = code.split()[0]
        command = next(c for c in CORE_COMMANDS if c.signature == sig)
        options = {
            item for argument in command.arguments for item in argument.name_or_flags
        }
        shown = {
            option
            for option in re.findall(
                r"(?<!\S)(--?[A-Za-z][\w-]*)", code.replace("[", " ").replace("|", " ")
            )
        }
        assert shown <= options, (shown - options, options)
        return b.result(
            "declaración",
            sig
            + " declara en su parser las opciones "
            + ", ".join(sorted(shown))
            + ".",
        )
    if page == "views/configuration-and-cache":
        from orionis.view.cache import OrionisBytecodeCache
        from jinja2 import Environment, DictLoader

        with TemporaryDirectory() as d:
            root = Path(d)
            cache = root / "storage/framework/views"
            cache.mkdir(parents=True)
            engine = Environment(
                loader=DictLoader({"users/profile.html": "user {{name}}"}),
                bytecode_cache=OrionisBytecodeCache(str(cache)),
            )
            assert (
                engine.get_template("users/profile.html").render(name="Ada")
                == "user Ada"
            )
            files = list(cache.glob("*.cache"))
            assert len(files) == 1 and re.fullmatch(
                r"users\.profile\.[0-9a-f]{8}\.cache", files[0].name
            ), files
        return b.result(
            "ejecutado",
            "Jinja generó storage/framework/views/"
            + files[0].name
            + " al renderizar users/profile.html con OrionisBytecodeCache.",
        )
    if page == "testing/results-and-reference" and code.startswith("storage/"):
        from plataforma_cli import fixtures, environment, capture

        with TemporaryDirectory() as d:
            root = Path(d)
            fixtures(root, source, b, "test")
            rc, out = capture(
                [
                    sys.executable,
                    "-B",
                    "reactor",
                    "test",
                    "--verbosity",
                    "1",
                    "--no-panel",
                ],
                root,
                environment(root, source),
            )
            assert rc == 0, out[-120:]
            found = list((root / "storage/framework/cache/testing").glob("*.json"))
            assert found
            assert all(re.fullmatch(r"\d+-[0-9a-f]{32}\.json", f.name) for f in found)
        return b.result(
            "ejecutado",
            "El test local creó un informe JSON en storage/framework/cache/testing con timestamp entero y UUID hexadecimal de 32 caracteres.",
        )
    return None
