"""Ejecutar los 342 bloques de bases de datos y validación. Requiere el entorno editable de v1.10.3."""

import argparse
import asyncio
from collections import Counter
from contextlib import closing
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from lote import DOCS, HERE, bloques, page_blocks, read, save
from repetir import check_origin
from datos_consultas import database_case, setup_database


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def png(width, height):
    import struct
    import zlib

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data))
        )

    header = struct.pack(">2I5B", width, height, 8, 0, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(bytes((width + 1) * height)))
        + chunk(b"IEND", b"")
    )


def prepare_validation(locale, blocks):
    page = locale + "/validation/constraints-and-reference"
    source = (DOCS / (page + ".md")).read_text("utf-8")
    sections = {
        section.splitlines()[0].strip(): section
        for section in re.split(r"^### ", source, flags=re.M)[1:]
    }
    imports = page_blocks(page)[0].code
    route_source = ["from orionis.support.facades import Route"]
    square = png(800, 800)
    uploads = {
        "File": (
            ("document.pdf", b"%PDF-1.7", "application/pdf"),
            (None, "not-a-file"),
        ),
        "Image": (
            ("avatar.png", square, "image/png"),
            ("notes.txt", b"plain text", "image/png"),
        ),
        "MimeTypes": (
            ("avatar.png", square, "image/png"),
            ("avatar.png", square, "text/plain"),
        ),
        "Dimensions": (
            ("square-800.png", square, "image/png"),
            ("wide-800x400.png", png(800, 400), "image/png"),
        ),
    }
    cases = []
    for b in blocks:
        rule = b.heading
        assert b.code in sections[rule]
        controller = re.search(r"class (\w+Controller)\(BaseController\):", b.code)[1]
        module = f"rule_{b.ordinal}"
        write(f"app/http/controllers/{module}.py", imports + "\n" + b.code)
        path = "/rules/" + rule
        route_source.extend(
            [
                f"from app.http.controllers.{module} import {controller}",
                f"Route.post({path!r}, {controller})",
            ]
        )
        if rule in uploads:
            good, bad = uploads[rule]
            accepted = {"files": {"value": good}}
            rejected = {"files": {"value": bad}}
            expected = {"filename": good[0], "size": len(good[1])}
        else:
            good, bad = [
                json.loads(data)
                for data in re.findall(
                    r"^\x60{3}json\n(.*?)^\x60{3}", sections[rule], re.M | re.S
                )
            ]
            accepted, rejected = {"json": good}, {"json": bad}
            expected = (
                {"accepted": True}
                if rule in {"StrongPassword", "ConfirmPassword"}
                else {"value": good["value"]}
            )
        cases.append((b, path, accepted, rejected, expected))
    write("routes/constraints.py", "\n".join(route_source))
    assert len(cases) == 49
    return cases


async def exercise_locale(locale, target):
    import httpx
    from orionis import Application
    from orionis.database.contracts.connection_manager import IConnectionManager

    rows = []
    os.environ.update(
        DB_CONNECTION="sqlite", DB_DATABASE=str(Path("examples.sqlite").resolve())
    )
    sys.path.insert(0, str(Path.cwd()))
    for package in ("app", "app/http", "app/http/controllers", "routes"):
        write(package + "/__init__.py", "")
    cases = list(
        b
        for b in bloques({"database", "validation"})
        if b.page.startswith(locale + "/")
    )
    requests = prepare_validation(
        locale, [b for b in cases if "/validation/" in b.page]
    )
    with closing(sqlite3.connect("examples.sqlite")) as conn:
        setup_database(conn)
    app = (
        Application(base_path=Path.cwd())
        .withRouting(api="routes/constraints.py")
        .create()
    )
    await app.boot()
    manager = await app.make(IConnectionManager)
    try:
        with closing(sqlite3.connect("examples.sqlite")) as reference:
            reference.create_function(
                "regexp", 2, lambda pattern, value: bool(re.search(pattern, value))
            )
            for b in [x for x in cases if "/database/" in x.page]:
                rows.append(await database_case(b, manager.connection(), reference))
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app),
            base_url="http://localhost",
            headers={"Accept": "application/json"},
        ) as client:
            for b, path, good, bad, expected in requests:
                valid = await client.post(path, **good)
                invalid = await client.post(path, **bad)
                response = valid.json()
                if b.heading == "TimezoneAware" and isinstance(
                    response.get("value"), str
                ):
                    from datetime import datetime

                    assert set(response) == set(expected) == {"value"}
                    assert datetime.fromisoformat(
                        response["value"]
                    ) == datetime.fromisoformat(expected["value"])
                    expected = response
                assert valid.status_code == 200 and response == expected, (
                    b.heading,
                    "valid",
                    valid.status_code,
                    response,
                    expected,
                )
                failure = invalid.json()
                assert invalid.status_code == 422, (
                    b.heading,
                    invalid.status_code,
                    failure,
                )
                issues = failure.get("errors", {}).get("value")
                assert (
                    isinstance(issues, list)
                    and issues
                    and all(
                        issue.get("message") and issue.get("rule") for issue in issues
                    )
                ), (b.heading, failure)
                rules = [issue["rule"] for issue in issues]
                expected_rule = RULE_KEYS.get(
                    b.heading, re.sub(r"(?<!^)([A-Z])", r"_\1", b.heading).lower()
                )
                assert rules == [expected_rule], (b.heading, rules, expected_rule)
                evidence = f"POST local {path}: 200 y {json.dumps(response, ensure_ascii=False)}; el ejemplo rechazado devolvió 422, campo value, regla {expected_rule} y mensaje no vacío."
                rows.append(b.result("ejecutado", evidence))
    finally:
        await manager.disconnect()
        await app.aclose()
    assert len(rows) == 171
    save(target, rows)


RULE_KEYS = {
    "TimezoneAware": "tz_aware",
    "TimezoneNaive": "tz_naive",
    "IpAddress": "ip",
    "MimeTypes": "mimetypes",
    "DecimalPlaces": "decimal",
    "GreaterThanOrEqualField": "gte",
    "LessThanOrEqualField": "lte",
    "GreaterThan": "gt",
    "GreaterThanOrEqual": "ge",
    "LessThan": "lt",
    "LessThanOrEqual": "le",
}


def main(repo, output):
    check_origin(repo)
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
        }
    }
    with TemporaryDirectory(prefix="orionis-previos-datos-") as workspace:
        for locale in ("en", "es"):
            directory = Path(workspace) / locale
            directory.mkdir()
            result = directory / "rows.tsv"
            subprocess.run(
                [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-B",
                    __file__,
                    "--locale",
                    locale,
                    "--output",
                    result,
                ],
                env=env,
                cwd=directory,
                check=True,
            )
            rows.extend(read(result))
    assert len(rows) == len(list(bloques({"database", "validation"}))) == 342
    save(output, rows)
    print(Counter(row["estado"] for row in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, nargs="?")
    parser.add_argument("--locale", choices=("en", "es"))
    parser.add_argument(
        "--output",
        type=lambda p: Path(p).resolve(),
        default=HERE / "datos_validacion.tsv",
    )
    args = parser.parse_args()
    if args.locale:
        asyncio.run(exercise_locale(args.locale, args.output))
    else:
        main(args.repo.resolve(), args.output)
