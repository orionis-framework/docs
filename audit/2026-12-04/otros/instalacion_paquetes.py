"""Exercise interactive selection, actual installation into the current venv and uv project resolution."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import tomllib

from comun_otros import ROOT, save
from instalacion_base import BLANK, argv, checkout, cohort, environment, require
from instalacion_tty import terminal


def fixture(base, env):
    p = checkout(ROOT.parent / "skeleton/skeleton-blank", BLANK, base / "blog", env)
    (p / ".env").write_text(
        'APP_NAME=blog\nCORS_ALLOW_ORIGINS="list:[]"\n', encoding="utf8"
    )
    require(["uv", "add", "--python", "3.14", "orionis==1.10.3"], p, env, timeout=480)
    bins = p / ".venv" / "Scripts"
    env.update(VIRTUAL_ENV=str(p / ".venv"), PATH=str(bins) + ";" + env["PATH"])
    require(["python", "-B", "reactor", "key:generate"], p, env)
    return p


def package_task(pair, only=None, label="package"):
    locale, mod, work = pair
    with TemporaryDirectory(
        prefix="orionis-pkg-", dir=work, ignore_cleanup_errors=True
    ) as tmp:
        base = Path(tmp)
        env = environment(base)
        project = fixture(base, env)
        rows = []
        for b in (b for b in cohort() if b.page.startswith(locale + "/" + mod + "/")):
            if only is not None and not only(b):
                continue
            good = []
            bad = []
            for i, line in enumerate(b.code.strip().splitlines()):
                args = argv(line)
                log = work / f"package-{locale}-{mod}-{b.ordinal}-{i}.log"
                try:
                    if args[-1] == "packages":
                        text, _ = terminal(args, project, env, work, "packages", log)
                        assert all(
                            label in text.lower()
                            for label in (
                                "optional features",
                                "mysql",
                                "s3",
                                "azure",
                                "installation canceled",
                            )
                        )
                        good.append(
                            f"{args[0]} packages mostró el catálogo; la selección 0 canceló"
                        )
                    elif "--list" in args:
                        output = require(args, project, env, log=log)
                        assert all(
                            k in output.lower()
                            for k in ("mysql", "pgsql", "s3", "azure", "gcs")
                        )
                        good.append("--list incluyó mysql, pgsql, s3, azure y gcs")
                    else:
                        output = require(args, project, env, timeout=480, log=log)
                        if args[0] == "uv":
                            opts = re.findall(r"\[([a-z0-9_-]+)\]", line)
                        else:
                            opts = [
                                n.removeprefix("extra:")
                                for n in args[args.index("packages") + 1 :]
                                if not n.startswith("-")
                            ]
                        assert opts
                        from packaging.requirements import Requirement
                        from packaging.utils import canonicalize_name

                        code = "import importlib.metadata as m,json; print(json.dumps([m.version('orionis'),m.requires('orionis'),{d.metadata['Name']:d.version for d in m.distributions()}]))"
                        framework, requirements, installed = json.loads(
                            require(["python", "-c", code], project, env).strip()
                        )
                        versions = {
                            canonicalize_name(k): v for k, v in installed.items()
                        }
                        names = {
                            r.name
                            for item in requirements
                            for r in [Requirement(item)]
                            if r.marker
                            and any(r.marker.evaluate({"extra": e}) for e in opts)
                            and not r.marker.evaluate({"extra": ""})
                        }
                        packages = {
                            n: versions[canonicalize_name(n)] for n in sorted(names)
                        }
                        assert framework == "1.10.3" and packages, (framework, packages)
                        if args[0] == "uv":
                            project_dependencies = tomllib.loads(
                                (project / "pyproject.toml").read_text("utf8")
                            )["project"]["dependencies"]
                            assert all(
                                any(
                                    re.search(r"(?i)orionis\[[^]]*\b" + o + r"\b", dep)
                                    for dep in project_dependencies
                                )
                                for o in opts
                            ), project_dependencies
                        good.append(
                            f"{' '.join(opts)} en Orionis {framework}: "
                            + ", ".join(f"{k}={v}" for k, v in packages.items())
                        )
                except Exception as exc:
                    bad.append(line + f" → {type(exc).__name__}: {exc}")
            r = b.result(
                "parcial" if bad and good else "bloqueado" if bad else "ejecutado",
                " | ".join(good)
                or "Comandos invocados en el entorno virtual del proyecto temporal.",
                " | ".join(bad),
            )
            rows.append(r)
            save(work / f"{label}-{locale}-{mod}.tsv", rows)
            print(b.page, b.ordinal, r["estado"], flush=True)
    return rows


if __name__ == "__main__":
    import sys

    work = Path(sys.argv[1]).resolve()
    with ThreadPoolExecutor(max_workers=2) as ex:
        list(
            ex.map(
                package_task,
                [
                    (loc, mod, work)
                    for loc in ("en", "es")
                    for mod in ("database", "storage")
                ],
            )
        )
