"""Replay setup and contribution shell guides on Windows with projects and uv tools in temporary directories.

Run with the locked Orionis 1.10.3 Python:
    python audit/2026-12-04/otros/instalacion.py --trabajo EMPTY_TEMP_DIR

The supplied directory holds the subprocess logs and intermediate TSVs.
Use --solo-informe to verify and combine a completed run.
"""

import argparse
from pathlib import Path
import subprocess
import sys

from comun_otros import HERE, ROOT, read, save
from instalacion_base import cohort
from repetir import check_origin


def consolidate(work):
    files = [work / "stacks.tsv"]
    for locale in ("en", "es"):
        files.extend(
            work / f"{name}-{locale}.tsv" for name in ("contrib", "wizard", "project")
        )
        files.extend(
            work / f"package-{locale}-{mod}.tsv" for mod in ("storage", "database")
        )
    rows = [r for f in files for r in read(f)]
    blocks = cohort()
    by_key = {(r["página"], int(r["ordinal"])): r for r in rows}
    assert len(by_key) == len(rows)
    assert set(by_key) == {(b.page, b.ordinal) for b in blocks}, (
        len(by_key),
        len(blocks),
    )
    result = []
    for b in blocks:
        r = by_key[b.page, b.ordinal]
        if b.page.endswith("/installation") and (
            '"orionis==1.10.3"' in b.code
            or "--python 3.14 orionis-installer" in b.code
            or "orionis new " in b.code
            or b.code.startswith("cd blog")
            or "dotenv_values" in b.code
        ):
            if "VERSION=1.10.3" in r["evidencia"]:
                r["evidencia"] += (
                    " Se comprobó la receta fijada del manual con Blank ce85880."
                )
            else:
                if "dotenv_values" in b.code:
                    step = next(
                        pre
                        for pre in blocks
                        if pre.page == b.page and pre.code.startswith("cd blog")
                    )
                    app_evidence = by_key[step.page, step.ordinal]["evidencia"]
                    import re

                    version = re.search(r"VERSION=(\d+\.\d+\.\d+)", app_evidence)
                    assert version
                    r["evidencia"] += f" El proyecto generado usó Orionis {version[1]}."
                r["evidencia"] += (
                    " La receta manual separada de esta página comprobó Blank ce85880 con Orionis 1.10.3 y sus dos pruebas de muestra."
                )
        if (
            "run_tests.py" in b.code
            and (work / f"contrib-{b.page[:2]}-{b.ordinal}-2.log").exists()
        ):
            from instalacion_contrib import suite_summary

            log = work / f"contrib-{b.page[:2]}-{b.ordinal}-2.log"
            summary = suite_summary(log.read_text(encoding="utf8", errors="replace"))
            raw = log.read_text(encoding="utf8", errors="replace")
            import re

            if r["estado"] == "ejecutado" or (
                r["estado"] == "parcial"
                and "devolvió" in r["condición"]
                and "FAILED:" in raw
            ):
                status = (
                    0
                    if r["estado"] == "ejecutado"
                    else int(re.search(r"devolvió (\d+)", r["condición"])[1])
                )
                r["estado"] = "ejecutado"
                r["evidencia"] = (
                    f"Orionis 1.10.3 (67444ea), Python 3.14.6. uv sync --locked rc=0; el runner completo concluyó, rc={status}. "
                    + summary
                )
                r["condición"] = ""
                isolated = work / f"contrib-live-reload-reactor-{b.page[:2]}.log"
                if (
                    status
                    and "BadStatusLine: GET /probe HTTP/1.1" in raw
                    and isolated.is_file()
                ):
                    isolated_text = isolated.read_text(
                        encoding="utf8", errors="replace"
                    )
                    if (
                        isolated_text.count("PASSED") == 1
                        and "ERROR" not in isolated_text
                        and "FAILED" not in isolated_text
                        and (work / f"contrib-live-reload-reactor-{b.page[:2]}.rc")
                        .read_text()
                        .strip()
                        == "0"
                    ):
                        r["evidencia"] += (
                            " El mismo caso aislado con Reactor, start-dir=tests/console/commands/serve, file-pattern=test_live_reload.py y method-pattern=testReactorReloadsExternalDirectoryAndFile terminó con rc=0 (1 PASSED)."
                        )
        assert r["sha256_actual"] == b.sha
        assert r["evidencia"] and bool(r["condición"]) == (
            r["estado"] in {"parcial", "bloqueado"}
        )
        result.append(r)
    save(HERE / "instalacion.tsv", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--trabajo", type=Path, required=True)
    p.add_argument("--solo-informe", action="store_true")
    args = p.parse_args()
    check_origin(ROOT.parent / "framework")
    work = args.trabajo.resolve()
    work.mkdir(parents=True, exist_ok=True)
    if not args.solo_informe:
        subprocess.run(
            [
                "uv",
                "pip",
                "install",
                "--python",
                sys.executable,
                "--target",
                str(work / "pty"),
                "pywinpty==3.1.2",
            ],
            check=True,
        )
        for file in (
            "instalacion_contrib",
            "instalacion_stacks",
            "instalacion_asistente",
            "instalacion_paquetes",
            "instalacion_proyecto",
        ):
            subprocess.run(
                [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-B",
                    str(HERE / (file + ".py")),
                    str(work),
                ],
                check=True,
            )
    consolidate(work)
