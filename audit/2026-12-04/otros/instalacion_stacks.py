"""Exercise the installer profiles and inspect the generated project in a temporary directory."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import tomllib

from comun_otros import save
from instalacion_base import argv, cohort, environment, require


def generated(base, args, env):
    from dotenv import dotenv_values

    name = args[args.index("new") + 1]
    opt = lambda flag, default: args[args.index(flag) + 1] if flag in args else default
    folder = base / opt("--path", name)
    for rel in ("pyproject.toml", "uv.lock", "reactor", ".env"):
        assert (folder / rel).is_file(), (rel, folder)
    assert (folder / ".venv").is_dir()
    meta = tomllib.loads((folder / "pyproject.toml").read_text("utf8"))["project"]
    config = dotenv_values(folder / ".env")
    assert config.get("APP_KEY") and config.get("APP_NAME") == name
    disk = opt("--default-storage", opt("--storage", "local"))
    db = opt("--default-database", opt("--database", "sqlite"))
    assert (
        config.get("FILESYSTEM_DISK", "local") == disk
        and config.get("DB_CONNECTION", "sqlite") == db
    ), (disk, db)
    if "--description" in args:
        assert meta["description"] == opt("--description", None)
    if "--author-name" in args:
        assert {
            "name": opt("--author-name", None),
            "email": opt("--author-email", None),
        } in meta["authors"]
    if "--git" in args:
        assert (folder / ".git").exists()
    dbnote = ""
    if "--migrate" in args:
        sqlitepath = folder / "database/database.sqlite"
        assert sqlitepath.is_file()
        with sqlite3.connect(sqlitepath) as connection:
            names = [
                r[0]
                for r in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
                )
            ]
        assert names
        dbnote = f"; SQLite contiene {', '.join(names[:12])}"
    framework = (
        require(
            [
                "uv",
                "run",
                "--locked",
                "python",
                "-c",
                "from orionis.metadata import VERSION; print(VERSION)",
            ],
            folder,
            env,
        )
        .strip()
        .splitlines()[-1]
    )
    return (
        f"{name}/{opt('--stack', 'blank')}: lock, entorno, APP_KEY presente; Orionis {framework}, {db}/{disk}"
        + ("; .git creado" if "--git" in args else "")
        + dbnote
    )


def task(pair):
    b, work = pair
    good = []
    bad = []
    with TemporaryDirectory(
        prefix="orionis-stack-", dir=work, ignore_cleanup_errors=True
    ) as tmp:
        base = Path(tmp)
        env = environment(base)
        for i, line in enumerate(b.code.splitlines(), 1):
            if not line.strip():
                continue
            args = argv(line)
            try:
                require(
                    args,
                    base,
                    env,
                    timeout=900,
                    log=work / f"stack-{b.page[:2]}-{b.ordinal}-{i}.log",
                )
                good.append(generated(base, args, env))
            except Exception as exc:
                bad.append(
                    f"{args[args.index('new') + 1]}: {type(exc).__name__}: {exc}"
                )
    row = b.result(
        "parcial" if good and bad else "bloqueado" if bad else "ejecutado",
        " | ".join(good) or "Se invocó uvx con el perfil y opciones literales.",
        " | ".join(bad),
    )
    print(b.page, b.ordinal, row["estado"], flush=True)
    return row


def stacks(work):
    todo = [
        (b, work)
        for b in cohort()
        if b.page.endswith("/installation")
        and "orionis new" in b.code
        and "--no-interaction" in b.code
    ]
    rows = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for r in pool.map(task, todo):
            rows.append(r)
            save(work / "stacks.tsv", rows)
    return rows


if __name__ == "__main__":
    import sys

    stacks(Path(sys.argv[1]).resolve())
