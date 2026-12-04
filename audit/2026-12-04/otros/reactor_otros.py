"""Run localized Reactor commands in disposable release projects, never a checkout."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
import os
from pathlib import Path
import re
import shlex
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from comun_otros import HERE, ROOT, read, seleccionar, save
from comun import page_blocks as python_blocks
from repetir import check_origin, git, historical

BLANK = "ce85880200c99768451c79b4e4c886ac345cffed"
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
SQL = "database/database.sqlite"
SECTIONS = {
    "cache",
    "cryptography",
    "database",
    "orm",
    "queues",
    "mail",
    "getting-started",
    "deployment",
    "storage",
}


def commands(b):
    if b.lang not in {"shell", "bash", "sh"} or b.page.split("/")[1] not in SECTIONS:
        return []
    parts = [
        shlex.split(s)
        for s in b.code.splitlines()
        if s.strip() and not s.lstrip().startswith("#")
    ]
    if not parts:
        return []
    for args in parts:
        if not ("reactor" in args or args[0] == "orionis"):
            return []
        if "packages" in args or "serve" in args or "new" in args:
            return []
    return parts


def execute(task):
    b, parts, archive, env = task
    if any("schedule:work" in args for args in parts):
        from agenda import agenda_instalacion

        return agenda_instalacion(b)
    observations = []
    failures = []
    locale = b.page.split("/")[0]
    for interface in ("orionis", "reactor"):
        grouped = [a for a in parts if (a[0] == "orionis") == (interface == "orionis")]
        if not grouped:
            continue
        with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            base = Path(tmp)
            with ZipFile(BytesIO(archive)) as z:
                z.extractall(base)
            (base / ".env").write_text(
                "APP_NAME=Docs\nAPP_ENV=testing\nAPP_KEY="
                + "a" * 32
                + "\nCORS_ALLOW_ORIGINS=list:[]\nQUEUE_CONNECTION=database\nTESTING_CACHE_RESULTS=bool:false\n",
                encoding="utf8",
            )
            defs = python_blocks(locale + "/orm/testing")
            for index, name in enumerate(
                (
                    "tests/database/test_database_reference.py",
                    "tests/database/fixtures/migrations/m010_entries.py",
                    "tests/database/fixtures/seeders/s010_entries.py",
                    "tests/database/test_migration_reference.py",
                )
                if b.page.endswith("/orm/testing")
                else ()
            ):
                dest = base / name
                dest.parent.mkdir(exist_ok=True, parents=True)
                if not (index == 0 and "make:test" in b.code):
                    dest.write_text(defs[index].code, "utf8")
            if b.page.endswith("/quick-start"):
                for target, snippet in zip(
                    (
                        "app/http/controllers/greeting_controller.py",
                        "routes/web.py",
                        "tests/test_greeting.py",
                    ),
                    python_blocks(b.page),
                    strict=True,
                ):
                    dest = base / target
                    dest.parent.mkdir(exist_ok=True, parents=True)
                    dest.write_text(snippet.code, "utf8")
            if any(t in b.code for t in ("migrate", "db:", " seed")):
                for i, name in [
                    (1, "database/migrations/m010_entries.py"),
                    (2, "database/seeders/s010_entries.py"),
                ]:
                    dest = base / name
                    dest.parent.mkdir(exist_ok=True, parents=True)
                    dest.write_text(defs[i].code, "utf8")
            if "reporting" in b.code:
                with (base / "bootstrap/app.py").open("a", encoding="utf8") as out:
                    out.write(
                        '\nfrom orionis.aio import Loop\nfrom orionis.database.contracts.connection_manager import IConnectionManager\nLoop.run(app.make(IConnectionManager)).addConnection("reporting", {"driver":"sqlite", "database":"database/reporting.sqlite"})\n'
                    )
            db = base / SQL
            db.parent.mkdir(exist_ok=True)
            with sqlite3.connect(db) as c:
                c.execute(
                    "create table if not exists products (id integer primary key, name text)"
                )

            def run(args, timeout=160):
                return subprocess.run(
                    args,
                    cwd=base,
                    env=env,
                    input="y\n",
                    text=True,
                    encoding="utf8",
                    errors="replace",
                    capture_output=True,
                    timeout=timeout,
                )

            reactor = [sys.executable, "-X", "utf8", "-B", "reactor"]
            cli = [
                str(
                    Path(sys.executable).with_name(
                        "orionis.exe" if os.name == "nt" else "orionis"
                    )
                )
            ]
            for a in grouped:
                tail = a[1:] if a[0] == "orionis" else a[a.index("reactor") + 1 :]
                name = tail[0]
                if name in {
                    "migrate:rollback",
                    "migrate:reset",
                    "migrate:refresh",
                    "migrate:status",
                    "db:seed",
                    "seed",
                }:
                    run(reactor + ["migrate"])
                if name.startswith("queue:") and name != "queue:migrate":
                    run(reactor + ["queue:migrate"])
                if name in {
                    "queue:retry",
                    "queue:forget",
                    "queue:failed",
                    "queue:clear",
                }:
                    from orionis.queues.entities.envelope import JobEnvelope
                    from orionis.queues.serializer import JobSerializer
                    from uuid import uuid4

                    ident = str(uuid4())
                    job = str(uuid4())
                    payload = JobSerializer().encodeEnvelope(
                        JobEnvelope(
                            id=job,
                            job="app.jobs.audit:AuditJob",
                            payload=b"{}",
                            connection="database",
                            queue="reports",
                            max_tries=1,
                            timeout=20.0,
                            backoff=(0.0,),
                        )
                    )
                    with sqlite3.connect(db) as c:
                        if name == "queue:clear":
                            c.execute(
                                "insert into jobs (id,queue,payload,attempts,available_at,reserved_until,reservation_token,created_at) values (?,?,?,0,0,NULL,NULL,0)",
                                (job, "reports", payload),
                            )
                        else:
                            c.execute(
                                "insert into failed_jobs (id,job_id,connection,queue,payload,attempts,exception_type,exception_message,traceback,failed_at) values (?,?,?,?,?,1,'ValueError','audit','audit',0)",
                                (ident, job, "database", "reports", payload),
                            )
                    tail = [ident if item == "FAILURE_ID" else item for item in tail]
                if "--database" in tail and "reporting" in tail and name == "db:seed":
                    run(reactor + ["migrate", "--database", "reporting"])
                bounded = name == "queue:work" and "--stop-when-empty" not in tail
                actual = tail + (["--stop-when-empty"] if bounded else [])
                run_args = (cli if interface == "orionis" else reactor) + actual
                try:
                    res = run(run_args)
                except subprocess.TimeoutExpired:
                    failures.append(
                        f"{interface} {' '.join(tail)}: tiempo de espera agotado (160 s)"
                    )
                    continue
                lines = [
                    s.strip()
                    for s in ANSI.sub("", res.stdout + "\n" + res.stderr).splitlines()
                    if s.strip()
                ]
                detail = next(
                    (s for s in reversed(lines) if any(c.isalnum() for c in s)),
                    "(silencio)",
                )
                detail = detail.replace(tmp, "<proyecto>")[:180]
                if (
                    name == "db:wipe"
                    and "--force" not in tail
                    and res.returncode == 1
                    and "requires --force" in " ".join(lines)
                ):
                    with sqlite3.connect(db) as c:
                        assert c.execute(
                            "select name from sqlite_master where name='products'"
                        ).fetchone()
                    observations.append(
                        interface
                        + " db:wipe sin terminal: rc=1, exigió --force y conservó products."
                    )
                    continue
                if not res.returncode and name in {
                    "queue:retry",
                    "queue:forget",
                    "queue:clear",
                    "queue:failed",
                }:
                    with sqlite3.connect(db) as c:
                        remaining = c.execute(
                            "select count(*) from failed_jobs"
                        ).fetchone()[0]
                        jobs = c.execute(
                            "select count(*) from jobs where queue='reports'"
                        ).fetchone()[0]
                    assert (name, remaining, jobs) in {
                        ("queue:failed", 1, 0),
                        ("queue:retry", 0, 1),
                        ("queue:forget", 0, 0),
                        ("queue:clear", 0, 0),
                    }
                    detail += f" [failed_jobs={remaining}; jobs en reports={jobs}]"
                if (
                    b.page.endswith("/orm/testing")
                    and name == "test"
                    and not "make:test" in b.code
                ):
                    if not re.search(
                        r"(?i)(passed|tests? run|tests?:|success|total|aprob)",
                        " ".join(lines),
                    ):
                        failures.append(
                            f"{interface} test: no se encontró el resumen de pruebas"
                        )
                if res.returncode:
                    failures.append(
                        f"{interface} {' '.join(tail)}: rc={res.returncode} {detail}"
                    )
                    continue
                # The CLI sometimes reports an error without a nonzero process status.
                bad = next(
                    (
                        s
                        for s in lines
                        if re.search(
                            r"(?i)(Traceback \(most recent|no such table|does not exist|not found|Error:|unknown command)",
                            s,
                        )
                    ),
                    None,
                )
                if name == "queue:failed":
                    assert any(
                        ident in line
                        and "attempts=1" in line
                        and "ValueError: audit" in line
                        for line in lines
                    )
                    detail += " [identificador del fallo y excepción cotejados]"
                if bad and "--help" not in a and name != "queue:failed":
                    failures.append(interface + " " + name + ": " + bad[:150])
                    continue
                if name.endswith(":migrate") or name in {
                    "migrate",
                    "db:wipe",
                    "migrate:fresh",
                    "migrate:reset",
                    "migrate:rollback",
                    "migrate:refresh",
                }:
                    with sqlite3.connect(db) as c:
                        tables = ",".join(
                            x[0]
                            for x in c.execute(
                                "select name from sqlite_master where type='table' order by name"
                            )
                        )
                    detail += " [SQLite: " + tables + "]"
                if bounded:
                    detail += " (arranque y fin en vacío con --stop-when-empty)"
                observations.append(f"{interface} {' '.join(tail)} → {detail}")
    st = (
        "parcial"
        if failures and observations
        else "bloqueado"
        if failures
        else "ejecutado"
    )
    return b.result(
        st,
        "; ".join(observations)
        or "Proyecto Blank y SQLite desechables; se invocó el comando de la guía.",
        " | ".join(failures),
    )


def main():
    check_origin(ROOT.parent / "framework")
    helpers = {}
    exec(historical("app_environment"), helpers)
    env = helpers["app_environment"]()
    env.update(
        PYTHONUTF8="1",
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONIOENCODING="utf-8",
        NO_COLOR="1",
    )
    env["PATH"] = (
        str(Path(sys.executable).parent)
        + os.pathsep
        + env.get("PATH", os.environ["PATH"])
    )
    archive = git(
        ROOT.parent / "skeleton/skeleton-blank", "archive", "--format=zip", BLANK
    )
    baseline = (
        read(HERE / "reactor.tsv")
        if "--retry" in sys.argv and (HERE / "reactor.tsv").exists()
        else []
    )
    accepted = {
        (r["página"], int(r["ordinal"])): r for r in baseline if not r["condición"]
    }
    tasks = [
        (b, c, archive, env)
        for b in seleccionar("operacion")
        if (c := commands(b)) and (b.page, b.ordinal) not in accepted
    ]
    rows = list(accepted.values())
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(execute, task): task[0] for task in tasks}
        for future in as_completed(futures):
            b = futures[future]
            try:
                r = future.result()
            except Exception as exc:
                r = b.result(
                    "bloqueado",
                    "El proceso aislado no completó la preparación del caso CLI.",
                    type(exc).__name__ + ": " + str(exc)[:450],
                )
            rows.append(r)
            save(HERE / "reactor.tsv", rows)
            if r["condición"]:
                print(r["página"], r["ordinal"], r["condición"][:300], flush=True)
    save(HERE / "reactor.tsv", rows)


if __name__ == "__main__":
    main()
