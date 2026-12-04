"""Run the localized Reactor commands against a fresh local application and SQLite database."""

import ast
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import socket
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import time
from urllib.request import urlopen

from comun_otros import seleccionar
from comun import page_blocks as python_blocks

HTTP_LOCK = threading.Lock()
ID = "866a127d-3185-4e5c-b21c-65eef9cd78a8"


def file(root, name, data):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, "utf8")


def fixtures(root, core, b, action):
    lang, slug = b.page.split("/", 1)
    for folder in ("app", "bootstrap", "config", "resources", "routes"):
        shutil.copytree(
            core / folder, root / folder, ignore=shutil.ignore_patterns("__pycache__")
        )
    for filename in ("reactor", "pyproject.toml"):
        shutil.copyfile(core / filename, root / filename)
    file(
        root,
        ".env",
        (core / ".env.example")
        .read_text("utf8")
        .replace(
            "APP_KEY=\n",
            'APP_KEY="base64:MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="\n',
        )
        + "\nQUEUE_FAILED_DB_CONNECTION=sqlite\nQUEUE_DB_CONNECTION=sqlite\nDB_TASK_CONNECTION=sqlite\n",
    )
    (root / "database").mkdir()
    (root / "database/database.sqlite").touch()

    def embed(chapter, n, name):
        file(root, name, python_blocks(lang + "/" + chapter)[n - 1].code)

    def cmd(chapter, n, stem):
        embed(chapter, n, "app/console/commands/" + stem + "_command.py")

    if not action.startswith("make:"):
        if action == "app:greet":
            chapter = slug if slug == "console" else "console/creating-commands"
            cmd(chapter, 1, "greet")
        elif action in ("reports:build-one", "app:parse-count"):
            n, stem = (
                (3, "build_report")
                if action == "reports:build-one"
                else (4, "parse_count")
            )
            cmd("console/creating-commands", n, stem)
        elif action in ("app:inspect-mode", "app:inspect-options", "app:info"):
            n, stem = {
                "app:inspect-mode": (1, "inspect_mode"),
                "app:inspect-options": (2, "inspect_options"),
                "app:info": (3, "application_info"),
            }[action]
            cmd("console/commands-and-arguments", n, stem)
        elif action in ("app:greet-route", "reports:run"):
            chapter = "console/command-routing"
            if action == "app:greet-route":
                embed(chapter, 3, "routes/console.py")
            else:
                embed(chapter, 4, "app/services/report_runner.py")
                embed(chapter, 5, "routes/console.py")
        elif action.startswith("schedule:") or action in (
            "reports:build",
            "reports:export",
        ):
            if slug == "console/scheduler-execution" or action == "reports:export":
                cmd("console/scheduler-execution", 2, "export_report")
                embed("console/scheduler-execution", 3, "app/console/scheduler.py")
            else:
                cmd("console/task-scheduling", 1, "scheduled_report")
                embed("console/task-scheduling", 2, "app/console/scheduler.py")
            if action == "schedule:work":
                file(
                    root,
                    "app/console/commands/scheduled_witness_command.py",
                    'from pathlib import Path\nfrom orionis.console.base import BaseCommand\nclass ScheduledWitnessCommand(BaseCommand):\n    signature="audit:tick"\n    description="Write local witness"\n    def handle(self):\n        Path("audit-tick").write_text("tick")\n        return 0\n',
                )
                p = root / "app/console/scheduler.py"
                s = p.read_text("utf8")
                s = re.sub(
                    r"(def tasks\([^\n]*\).*?:\n)",
                    r'\1        schedule.command("audit:tick").everySeconds(1)\n',
                    s,
                )
                p.write_text(s, "utf8")
        elif action.startswith("mcp:"):
            file(
                root,
                "app/mcp/servers/catalog.py",
                'from orionis.mcp import Server\nclass Catalog(Server):\n    name="catalog"\n    version="1.0"\n',
            )
            file(
                root,
                "routes/ai.py",
                'from app.mcp.servers.catalog import Catalog\nfrom orionis.support.facades import Mcp\nMcp.local("catalog", Catalog)\n',
            )
    if action == "test":
        with (root / ".env").open("a", encoding="utf8") as f:
            f.write("\nTESTING_CACHE_RESULTS=bool:true\n")
        embed("testing/writing-and-running-tests", 2, "tests/unit/test_price.py")
        file(
            root,
            "tests/unit/test_invoice_probe.py",
            "from orionis.test import TestCase\nclass TestInvoice(TestCase):\n    def testCalculateTotal(self):\n        assert 3*4==12\n",
        )
        for name in ("tests/__init__.py", "tests/unit/__init__.py"):
            file(root, name, "")
    if action in ("migrate", "seed", "db:seed") or action.startswith(
        ("db:", "migrate:")
    ):
        file(
            root,
            "database/migrations/m0000000001_create_products.py",
            'from orionis.database import Migration\nfrom orionis.support.facades import DB\nclass CreateProducts(Migration):\n    async def up(self):\n        await DB.statement("CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT)")\n    async def down(self):\n        await DB.statement("DROP TABLE products")\n',
        )
        file(
            root,
            "database/seeders/s0000000001_products.py",
            'from orionis.database import Seeder\nfrom orionis.support.facades import DB\nclass Products(Seeder):\n    async def run(self):\n        await DB.table("products").insert({"name":"audit"})\n',
        )
    if action.startswith("bootstrap:"):
        # Provision the missing target instead of exercising only an already-installed project.
        fk = action.split(":")[1]
        if fk == "config":
            (root / "config/http_client.py").unlink(missing_ok=True)
        elif fk == "lifespan":
            p = root / "bootstrap/app.py"
            s = p.read_text("utf8")
            p.write_text(
                s.replace(
                    "from bootstrap.lifespan import register_lifespan_callbacks", ""
                ).replace("register_lifespan_callbacks(app)", ""),
                "utf8",
            )
            (root / "bootstrap/lifespan.py").unlink(missing_ok=True)
        else:
            target = root / f"routes/{fk}.py"
            target.unlink(missing_ok=True)
            p = root / "bootstrap/app.py"
            s = p.read_text("utf8")
            p.write_text(s.replace(f'    {fk}="routes/{fk}.py",\n', ""), "utf8")


def environment(root, core):
    venv = Path(sys.executable).parent
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join((str(root), str(core))),
        "PATH": str(venv) + os.pathsep + os.environ["PATH"],
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
        "PYTHONUNBUFFERED": "1",
        "NO_COLOR": "1",
        "UV_OFFLINE": "1",
        "UV_NO_SYNC": "1",
        "UV_PROJECT_ENVIRONMENT": str(venv.parent),
        "VIRTUAL_ENV": str(venv.parent),
    }
    for k in list(env):
        if k.startswith(
            ("APP_", "DB_", "QUEUE_", "TASKS_", "ORIONIS_", "REDIS_", "AWS_", "MAIL_")
        ):
            env.pop(k)
    return env


def tokens(line):
    args = shlex.split(line)
    offset = (
        args.index("orionis") + 1 if "orionis" in args else args.index("reactor") + 1
    )
    return args, args[offset]


def capture(args, root, env, input_data="", timeout=75):
    proc = subprocess.run(
        args,
        cwd=root,
        env=env,
        input=input_data,
        capture_output=True,
        text=True,
        encoding="utf8",
        errors="replace",
        timeout=timeout,
    )
    return proc.returncode, proc.stdout + proc.stderr


def database(root):
    with closing(sqlite3.connect(root / "database/database.sqlite")) as con:
        return {
            r[0]: con.execute(
                'SELECT COUNT(*) FROM "' + r[0].replace('"', '""') + '"'
            ).fetchone()[0]
            for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        }


def live(args, action, root, env):
    import psutil

    http = action == "serve"
    port = int(args[args.index("--port") + 1]) if "--port" in args else 8000
    with HTTP_LOCK if http else threading.Lock():
        if http:
            with socket.socket() as probe:
                probe.bind(("127.0.0.1", port))
        with (root / "live.log").open("w", encoding="utf8") as output:
            proc = subprocess.Popen(
                args,
                cwd=root,
                env=env,
                stdout=output,
                stderr=output,
                stdin=subprocess.DEVNULL,
            )
            try:
                deadline = time.monotonic() + 55
                while time.monotonic() < deadline and proc.poll() is None:
                    if http:
                        try:
                            with urlopen(
                                f"http://127.0.0.1:{port}/up", timeout=0.4
                            ) as res:
                                assert res.status == 200
                                return f"GET /up en {port} devolvió 200."
                        except OSError:
                            pass
                    elif (root / "audit-tick").exists():
                        return "El trabajador arrancó la agenda y ejecutó el trabajo audit:tick en memoria."
                    time.sleep(0.15)
                raise AssertionError(
                    "Proceso sin testigo. "
                    + (root / "live.log").read_text("utf8", errors="replace")[-600:]
                )
            finally:
                if proc.poll() is None:
                    ps = psutil.Process(proc.pid)
                    children = ps.children(recursive=True)
                    for obj in reversed([ps] + children):
                        try:
                            obj.terminate()
                        except psutil.NoSuchProcess:
                            pass
                    psutil.wait_procs([ps, *children], timeout=4)
                proc.wait(timeout=4)


def execute(line, b, core):
    args, action = tokens(line)
    with TemporaryDirectory() as td:
        root = Path(td)
        fixtures(root, core, b, action)
        env = environment(root, core)
        if args[0] == "orionis":
            args[0] = str(
                Path(sys.executable).with_name(
                    "orionis.exe" if os.name == "nt" else "orionis"
                )
            )
        elif args[0] == "python":
            args[0] = sys.executable
        prefix = [sys.executable, "-B", "reactor"]
        if action.startswith("db:") or action in (
            "seed",
            "migrate:fresh",
            "migrate:refresh",
            "migrate:reset",
            "migrate:rollback",
            "migrate:status",
        ):
            rc, log = capture(prefix + ["migrate", "--database", "sqlite"], root, env)
            assert rc == 0, log[-420:]
        if action.startswith("queue:") and action != "queue:migrate":
            rc, log = capture(prefix + ["queue:migrate"], root, env)
            assert rc == 0, log[-420:]
            if action in ("queue:forget", "queue:failed", "queue:retry", "queue:work"):
                import msgspec
                from orionis.queues.entities.envelope import JobEnvelope

                file(
                    root,
                    "app/jobs/probe.py",
                    'from pathlib import Path\nfrom orionis.queues import BaseJob\nclass Job(BaseJob):\n    __slots__=()\n    async def handle(self):\n        Path("queue-worked").write_text("processed")\n',
                )
                encoded = msgspec.json.encode(
                    JobEnvelope(
                        id=ID,
                        job="app.jobs.probe:Job",
                        payload=msgspec.msgpack.encode({}),
                        connection="database",
                        queue="critical" if action == "queue:work" else "reports",
                        max_tries=1,
                        timeout=10,
                        backoff=(0,),
                    )
                )
                with closing(sqlite3.connect(root / "database/database.sqlite")) as db:
                    if action == "queue:work":
                        db.execute(
                            "INSERT INTO jobs (id,queue,payload,attempts,available_at,created_at) VALUES (?,?,?,?,?,?)",
                            (ID, "critical", encoded, 0, 0.0, 0.0),
                        )
                    else:
                        db.execute(
                            "INSERT INTO failed_jobs VALUES (?,?,?,?,?,?,?,?,?,?)",
                            (
                                ID,
                                ID,
                                "database",
                                "reports",
                                encoded,
                                1,
                                "ValueError",
                                "local test",
                                "",
                                0.0,
                            ),
                        )
                    db.commit()
        cleanup_paths = {
            "clear:cache": "storage/framework/cache/data/audit.json",
            "clear:logs": "storage/logs/daily_audit.log",
            "clear:testing": "storage/framework/cache/testing/audit.json",
            "clear:views": "storage/framework/views/audit.cache",
            "optimize:clear": "app/__pycache__/audit.pyc",
        }
        if action in cleanup_paths:
            file(root, cleanup_paths[action], "sample")
        if action == "make:facade" and "--contract" in args:
            file(
                root,
                "app/services/catalog.py",
                "class Catalog:\n    def find(self, identifier: int) -> str:\n        return str(identifier)\n",
            )
        if action == "key:generate":
            path = root / ".env"
            path.write_text(
                re.sub(r"^APP_KEY=.*$", "APP_KEY=", path.read_text("utf8"), flags=re.M),
                "utf8",
            )
        fail_fast = (
            action == "test"
            and "--fail-fast" in args
            and b.page.endswith("testing/results-and-reference")
        )
        if fail_fast:
            file(
                root,
                "tests/unit/test_aaa_stop.py",
                'from pathlib import Path\nfrom orionis.test import TestCase\nclass TestStop(TestCase):\n    def test01Fails(self):\n        assert False, "fallo sintético"\n    def test02Continues(self):\n        Path("continued").write_text("ok")\n',
            )
            with (root / ".env").open("a", encoding="utf8") as config:
                config.write("\nTESTING_FAIL_FAST=bool:true\n")
        if action == "queue:clear":
            with closing(sqlite3.connect(root / "database/database.sqlite")) as db:
                for i, queue in enumerate(("reports", "other")):
                    db.execute(
                        "INSERT INTO jobs (id,queue,payload,attempts,available_at,created_at) VALUES (?,?,?,?,?,?)",
                        (str(i), queue, b"{}", 0, 0, 0),
                    )
                db.commit()
        if action in ("serve", "schedule:work"):
            return live(args, action, root, env)
        snapshot = lambda: {
            p.relative_to(root).as_posix()
            for p in root.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts
        }
        before = snapshot()
        if action == "mcp:start":
            data = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "server/discover",
                "params": {
                    "_meta": {
                        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                        "io.modelcontextprotocol/clientCapabilities": {},
                    }
                },
            }
            with subprocess.Popen(
                args,
                cwd=root,
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf8",
            ) as proc:
                try:
                    proc.stdin.write(json.dumps(data) + "\n")
                    proc.stdin.flush()
                    with ThreadPoolExecutor(max_workers=1) as executor:
                        out = executor.submit(proc.stdout.readline)
                        try:
                            answer = out.result(55)
                        finally:
                            if not out.done():
                                proc.kill()
                    assert json.loads(answer)["id"] == 1 and "result" in json.loads(
                        answer
                    ), answer
                    proc.stdin.close()
                    assert proc.wait(timeout=5) == 0
                finally:
                    if proc.poll() is None:
                        proc.kill()
            return "server/discover devolvió un resultado JSON-RPC con id=1 por STDIO."
        interactive_packages = action == "packages" and "--list" not in args
        if interactive_packages:
            env["TTY_INTERACTIVE"] = "1"
        rc, log = capture(args, root, env, "0\n" if interactive_packages else "")
        clean = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", log)
        if action == "db:wipe" and "--force" not in args:
            assert (
                rc == 1 and "requires --force" in clean and "products" in database(root)
            ), (rc, clean[-260:])
            # Redirected stdin is genuine in the first run. In the second, emulate a
            # terminal's isatty() flag so Rich can read a deterministic affirmative.
            file(
                root,
                "audit_input/sitecustomize.py",
                "import sys\nsys.stdin.isatty = lambda: True\n",
            )
            tty_env = dict(
                env,
                PYTHONPATH=str(root / "audit_input") + os.pathsep + env["PYTHONPATH"],
                TTY_INTERACTIVE="1",
            )
            rc, second = capture(args, root, tty_env, "y\n")
            assert rc == 0 and "products" not in database(root), (rc, second[-350:])
            return "Sin TTY devolvió 1 y conservó products. Con stdin que simula un TTY y respuesta y eliminó las tablas del SQLite temporal."
        if fail_fast:
            enabled = args[args.index("--fail-fast") + 1] == "1"
            assert rc != 0 and (root / "continued").is_file() != enabled, (
                rc,
                enabled,
                clean[-320:],
            )
            return f"El primer caso falló; el caso posterior {'se omitió' if enabled else 'se ejecutó y dejó su archivo'} (salida {rc})."
        if action == "app:parse-count" and args[-1] in ("invalid", "0"):
            assert rc != 0 and (
                "decimal digits" in clean.lower() or "positive" in clean.lower()
            ), clean[-350:]
            return f"El argumento {args[-1]} fue rechazado (salida {rc})."
        assert rc == 0, f"rc={rc} " + clean[-575:]
        if "--help" in args or "-h" in args or "--usage" in args:
            assert action in clean and (
                "usage" in clean.lower() or "options" in clean.lower()
            ), clean[-330:]
            return "Ayuda de " + action + " con uso y opciones (salida 0)."
        if action.startswith(("make:", "bootstrap:")):
            added = sorted(
                p for p in snapshot() - before if p.endswith((".py", ".pyi"))
            )
            assert added, clean[-550:]
            for f in added:
                ast.parse((root / f).read_text("utf8"))
            if action == "make:facade":
                stub = next(root / path for path in added if path.endswith(".pyi"))
                if "--contract" in args:
                    assert "def find(" in stub.read_text("utf8")
            display = [
                re.sub(
                    r"(?<=database/migrations/m)\d{14}(?=_)", "<AAAAMMDDhhmmss>", path
                )
                for path in added
            ]
            return "Creó " + ", ".join(display) + "; sintaxis Python válida."
        if action in ("migrate", "seed") or action.startswith(
            ("migrate:", "db:", "queue:", "schedule:migrate")
        ):
            tables = database(root)
            if action in ("migrate", "seed", "db:seed"):
                assert tables.get("products") == 1, tables
            if action in ("migrate:fresh", "migrate:refresh"):
                assert tables.get("products") == 0, tables
            if action in ("migrate:reset", "migrate:rollback", "db:wipe"):
                assert "products" not in tables, tables
            if action in ("db:show", "db:table", "migrate:status"):
                assert "products" in clean.lower(), clean[-360:]
            if action in ("queue:forget", "queue:retry"):
                assert tables.get("failed_jobs") == 0, tables
            if action == "queue:failed":
                assert ID in clean and tables["failed_jobs"] == 1, (
                    tables,
                    clean[-250:],
                )
            if action == "queue:clear":
                with closing(sqlite3.connect(root / "database/database.sqlite")) as db:
                    assert db.execute("SELECT queue FROM jobs").fetchall() == [
                        ("other",)
                    ], tables
            if action == "queue:retry":
                assert tables.get("jobs") == 1, tables
            if action == "queue:migrate":
                assert {"jobs", "failed_jobs"} <= tables.keys(), tables
            if action == "schedule:migrate":
                assert tables.get("scheduler_tasks") == 0, tables
            if action == "queue:work":
                assert (root / "queue-worked").read_text() == "processed" and tables[
                    "jobs"
                ] == tables["failed_jobs"] == 0, tables
                return "El trabajador ejecutó el trabajo critical, escribió su archivo, vació jobs y finalizó al agotarse la cola."
            return f"{action} devolvió 0. SQLite tras la orden: " + ", ".join(
                f"{k}={v}" for k, v in sorted(tables.items())
            )
        if action == "mcp:start":
            assert '"jsonrpc"' in clean and '"id":1' in clean.replace(" ", ""), clean
            return "La sesión MCP STDIO local respondió a la solicitud con id=1."
        if action in ("down", "up"):
            assert (
                root / "storage/framework/maintenance"
            ).read_text().strip() == action
            return "El archivo storage/framework/maintenance contiene " + action + "."
        if action == "key:generate":
            key = next(
                ln
                for ln in (root / ".env").read_text().splitlines()
                if ln.startswith("APP_KEY=")
            )
            import base64

            actual = re.search(r"base64:([A-Za-z0-9+/]+=*)", key)[1]
            assert len(base64.b64decode(actual, validate=True)) == 32
            return (
                "APP_KEY pasó de vacío a una clave AES de 32 bytes en el .env temporal."
            )
        if action == "test":
            files = list((root / "storage/framework/cache/testing").glob("*.json"))
            assert len(files) == 1, files
            cases = json.loads(files[0].read_text("utf8"))
            assert cases and all(c["status"] == "PASSED" for c in cases), cases
            return (
                "El informe JSON de Reactor registró PASSED para "
                + ", ".join(c["method"] for c in cases)
                + "."
            )
        if action in cleanup_paths:
            assert not (root / cleanup_paths[action]).exists(), clean[-260:]
            return "Eliminó el archivo de control " + cleanup_paths[action] + "."
        if action == "optimize":
            match = re.search(
                r"Validated (\d+) Python file\(s\) without writing bytecode", clean
            )
            assert match and int(match[1]) > 0, clean[-280:]
            return f"Validó {match[1]} archivos Python del proyecto en memoria."
        if action == "packages":
            if interactive_packages:
                assert "cancel" in clean.lower(), clean[-360:]
                return "El selector de paquetes aceptó 0 y confirmó la cancelación."
            assert "redshift" in clean.lower() and "group:docs" in clean.lower(), clean[
                -360:
            ]
            return "El catálogo incluyó redshift y el grupo opcional group:docs."
        if action in ("reports:build-one", "reports:run"):
            marker = next(root.rglob("42.txt"))
            assert "42" in marker.read_text("utf8")
            return (
                "Escribió el informe 42 en " + marker.relative_to(root).as_posix() + "."
            )
        if action == "app:greet" and "--quiet" in args:
            assert "Ada" not in clean, clean
            return "El modo --quiet suprimió el saludo a Ada."
        if action in ("app:greet", "app:greet-route"):
            count = int(args[args.index("--times") + 1]) if "--times" in args else 1
            assert clean.count("Ada") == count, clean[-280:]
            return f"Se imprimió el saludo a Ada {count} vez/veces."
        if action == "app:inspect-mode":
            selected = (
                "normal"
                if "--mode" not in args
                else ("safe" if "safe" in args else "fast")
            )
            assert selected in clean, clean
            return "El argumento mode se resolvió como " + selected + "."
        if action == "route:list":
            match = re.search(r"Showing \[(\d+)\] routes", clean)
            assert match and int(match[1]) > 0 and "GET" in clean, clean[-360:]
            return f"La tabla mostró {match[1]} rutas y el verbo GET."
        expected = {
            "env": ["development"],
            "about": ["1.10.3"],
            "list": ["make:console-command"],
            "mcp:list": ["catalog"],
            "app:info": ["Example application CLI"],
            "app:inspect-options": ["csv", "preview", "urgent", "paid", "email"],
            "reports:export": ["2026-10", "json"],
            "reports:build": ["1"],
            "schedule:list": [
                "reports:export"
                if b.page.endswith("scheduler-execution")
                else "reports:build"
            ],
        }
        if action in expected:
            for wanted in expected[action]:
                assert wanted in clean, clean[-420:]
            return (
                "Se comprobó en la salida de "
                + action
                + ": "
                + ", ".join(expected[action])
                + "."
            )
        lines = [
            s.strip()
            for s in clean.splitlines()
            if s.strip()
            and not set(s.strip()) <= set("─╭╮╰╯│-=+ ")
            and "Loading application" not in s
        ]
        return (
            action
            + " terminó con salida 0. "
            + (" ".join(lines[-2:])[:155] if lines else "El comando no imprimió texto.")
        )


def shell_rows(core, keys=None):
    blocks = [
        b
        for b in seleccionar("plataforma")
        if b.lang != "text" and (keys is None or (b.page, b.ordinal) in keys)
    ]
    jobs = [
        (b, line.strip())
        for b in blocks
        for line in b.code.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]

    def check(item):
        b, line = item
        try:
            return True, execute(line, b, core)
        except Exception as e:
            return False, f"{type(e).__name__}: {e}"

    with ThreadPoolExecutor(max_workers=6) as pool:
        outcomes = list(pool.map(check, jobs))
    groups = {}
    for (b, line), (ok, observation) in zip(jobs, outcomes, strict=True):
        groups.setdefault(b, []).append((line, ok, observation))
    rows = []
    for b, results in groups.items():
        done = [f"{line} → {proof}" for line, ok, proof in results if ok]
        missing = [f"{line}: {why}" for line, ok, why in results if not ok]
        rows.append(
            b.result(
                ("parcial" if done else "bloqueado") if missing else "ejecutado",
                " | ".join(done) or "Se inició la prueba local de la orden.",
                " | ".join(missing),
            )
        )
    return rows
