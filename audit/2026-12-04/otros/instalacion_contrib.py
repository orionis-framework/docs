"""Run the three contribution shell blocks in an isolated checkout of the git tag."""

from concurrent.futures import ThreadPoolExecutor
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from comun_otros import ROOT, save
from instalacion_base import checkout, cohort, environment, run, argv, TAG


def suite_summary(output):
    fields = re.findall(
        r"^\s*│\s*(\d+)\s*│\s*(\d+)\s*│\s*(\d+)\s*│\s*(\d+)\s*│\s*(\d+)\s*│\s*$",
        output,
        re.M,
    )
    stats = tuple(sum(map(int, v)) for v in zip(*fields)) if fields else ()
    failures = [
        line.strip()
        for line in output.splitlines()
        if re.search(
            r"(?:^FAILED:|^FAIL:|^ERROR:|failed with|failed suites|test suites failed)",
            line,
            re.I,
        )
    ]
    errors = [
        re.sub(r"^[│\s💥]+|[│\s]+$", "", line)
        for line in output.splitlines()
        if "💥" in line and "Error:" in line
    ]
    if (
        "BadStatusLine: GET /probe HTTP/1.1" in output
        and "testReactorReloadsExternalDirectoryAndFile" in output
    ):
        errors.append(
            "tests.console.commands.serve.test_live_reload.TestLiveReload.testReactorReloadsExternalDirectoryAndFile, http.client.BadStatusLine: GET /probe HTTP/1.1"
        )
    return (
        f"{len(fields)} resúmenes de Reactor (total/aprobados/fallidos/errores/omitidos={stats}). "
        + " / ".join([*failures[-4:], *errors][:6])
    )[:650]


def contribute(locale, work):
    rows = []
    with TemporaryDirectory(
        prefix="orionis-contrib-", dir=work, ignore_cleanup_errors=True
    ) as tmp:
        base = Path(tmp)
        env = environment(base)
        project = checkout(ROOT.parent / "framework", TAG, base / "core", env)
        env["UV_PROJECT_ENVIRONMENT"] = str(base / "venv")
        for b in (b for b in cohort() if b.page == locale + "/contribute/guide"):
            good = []
            bad = []
            for i, line in enumerate(b.code.splitlines(), 1):
                if not line.strip():
                    continue
                log = work / f"contrib-{locale}-{b.ordinal}-{i}.log"
                try:
                    code, msg = run(argv(line), project, env, timeout=9000, log=log)
                    tail = msg.rstrip().splitlines()
                    if "run_tests.py" in line:
                        result = suite_summary(msg)
                        if (
                            code
                            and "BadStatusLine: GET /probe HTTP/1.1" in msg
                            and "testReactorReloadsExternalDirectoryAndFile" in msg
                        ):
                            retry_args = [
                                "uv",
                                "run",
                                "python",
                                "-B",
                                "reactor",
                                "test",
                                "--start-dir",
                                "tests/console/commands/serve",
                                "--file-pattern",
                                "test_live_reload.py",
                                "--method-pattern",
                                "testReactorReloadsExternalDirectoryAndFile",
                                "--no-panel",
                                "--verbosity",
                                "1",
                            ]
                            retry_status, _ = run(
                                retry_args,
                                project,
                                env,
                                timeout=450,
                                log=work / f"contrib-live-reload-reactor-{locale}.log",
                            )
                            (
                                work / f"contrib-live-reload-reactor-{locale}.rc"
                            ).write_text(str(retry_status), encoding="utf8")
                    else:
                        result = " / ".join(tail[-3:])[-350:] or "sin diagnósticos"
                    if code:
                        bad.append(f"{line} devolvió {code}: {result}")
                    else:
                        good.append(f"{line} → 0; {result}")
                except Exception as exc:
                    bad.append(f"{line}: {type(exc).__name__}: {exc}")
            row = b.result(
                "parcial" if good and bad else "bloqueado" if bad else "ejecutado",
                " | ".join(good) or "Se invocó el comando literal en el tag 67444ea.",
                " | ".join(bad),
            )
            rows.append(row)
            print(locale, "contrib", b.ordinal, row["estado"], flush=True)
            save(work / f"contrib-{locale}.tsv", rows)
    return rows


def both(work):
    with ThreadPoolExecutor(max_workers=2) as pool:
        return list(pool.map(lambda lang: contribute(lang, work), ("en", "es")))


if __name__ == "__main__":
    import sys

    both(Path(sys.argv[1]).resolve())
