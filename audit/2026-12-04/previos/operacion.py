"""Reproduce scheduler, HTTP client, Blank starter, testing and logging observations."""

import argparse
import asyncio
from collections import Counter
from io import BytesIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from lote import AUDIT, HERE, ROOT, bloques, page_blocks, read, save
from repetir import check_origin, git, historical

BLANK = "ce85880200c99768451c79b4e4c886ac345cffed"
GROUPS = ("calendario", "http", "blank", "logging")
SECTIONS = {"console", "http-client", "testing", "getting-started", "logging"}


async def application(group, locale):
    from orionis import Application
    from orionis.foundation.config.http_client import HttpClientProfile
    from orionis.metadata import VERSION

    assert VERSION == "1.10.3"
    if group == "blank":
        from aplicacion import blank

        return await blank(locale)
    app = Application(base_path=Path.cwd()).withRouting(console=[])
    app.withConfigApp(timezone="UTC")
    if group == "http":
        from aplicacion import ORIGIN

        app.withConfigHttpClient(
            allowed_origins=[ORIGIN],
            clients={"catalog": HttpClientProfile(base_url=ORIGIN)},
        )
    app.create()
    await app.boot()
    try:
        if group == "calendario":
            from calendario import exercise_calendar

            return await exercise_calendar(app, locale)
        from aplicacion import requests

        return await requests(app, locale)
    finally:
        await app.aclose()


def worker(group, locale):
    if group == "logging":
        witness = subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                "-B",
                str(AUDIT / "logging_example.py"),
                locale,
            ],
            text=True,
            capture_output=True,
        )
        assert witness.returncode == 0, witness.stderr
        assert "daily file contained INFO record" in witness.stdout
        controller, route = page_blocks(locale + "/logging")[:2]
        return [
            controller.result(
                "ejecutado",
                "El controlador escribió INFO event=report-status-read en el archivo diario de la aplicación y devolvió HTTP 200 con status=ready.",
            ),
            route.result(
                "ejecutado",
                'Petición ASGI GET /reports/status a la ruta literal: HTTP 200 y JSON {"status":"ready"}; se completó el lifespan.',
            ),
        ]
    sys.path.insert(0, str(Path.cwd()))
    return asyncio.run(application(group, locale))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core", type=Path)
    parser.add_argument(
        "--blank-repo", type=Path, default=ROOT.parent / "skeleton/skeleton-blank"
    )
    parser.add_argument("--worker", choices=GROUPS)
    parser.add_argument("--locale", choices=("en", "es"))
    parser.add_argument("--group", choices=GROUPS, action="append")
    parser.add_argument("--output", type=Path, default=HERE / "operacion.tsv")
    args = parser.parse_args()
    if args.worker:
        save(args.output, worker(args.worker, args.locale))
        return
    core = args.core.resolve()
    check_origin(core)
    namespace = {}
    exec(historical("app_environment"), namespace)
    env = namespace["app_environment"]()
    env.update(
        PYTHONUTF8="1", APP_ENV="testing", APP_NAME="Audit Blank", APP_TIMEZONE="UTC"
    )
    groups = args.group or GROUPS
    rows = []
    for locale in ("en", "es"):
        for group in groups:
            with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
                root = Path(tmp)
                if group == "blank":
                    with ZipFile(
                        BytesIO(
                            git(
                                args.blank_repo.resolve(),
                                "archive",
                                "--format=zip",
                                BLANK,
                            )
                        )
                    ) as template:
                        template.extractall(root)
                    (root / ".env").write_text(
                        "APP_ENV=testing\nAPP_NAME=Audit Blank\nTESTING_CACHE_RESULTS=bool:true\n",
                        encoding="utf-8",
                    )
                output = root / "observed.tsv"
                command = [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-B",
                    __file__,
                    str(core),
                    "--worker",
                    group,
                    "--locale",
                    locale,
                    "--output",
                    str(output),
                ]
                res = subprocess.run(
                    command,
                    cwd=tmp,
                    env=env,
                    text=True,
                    encoding="utf8",
                    capture_output=True,
                    timeout=180,
                )
                if res.returncode:
                    raise RuntimeError(
                        f"{locale}/{group}\n" + (res.stdout + "\n" + res.stderr)[-3300:]
                    )
                rows.extend(read(output))
    if not args.group:
        assert {(r["página"], int(r["ordinal"])) for r in rows} == {
            (b.page, b.ordinal) for b in bloques(SECTIONS)
        }
    elif args.output.exists():
        updated = {(r["página"], int(r["ordinal"])) for r in rows}
        rows.extend(
            r
            for r in read(args.output)
            if (r["página"], int(r["ordinal"])) not in updated
        )
    save(args.output, rows)
    print(Counter(r["estado"] for r in rows))


if __name__ == "__main__":
    main()
