"""Exercise the pinned wizard and the uv persistent-tool operations with isolated tool directories."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from comun_otros import save
from instalacion_base import argv, cohort, environment, require
from instalacion_stacks import generated
from instalacion_tty import terminal


def wizard(pair):
    locale, work = pair
    rows = []
    with TemporaryDirectory(
        prefix="orionis-wizard-", dir=work, ignore_cleanup_errors=True
    ) as tmp:
        base = Path(tmp)
        env = environment(base)
        for b in (
            b for b in cohort() if b.page == locale + "/getting-started/installation"
        ):
            code = b.code.strip()
            pinned_wizard = code.endswith("orionis new blog") and code.startswith(
                "uvx "
            )
            version_help = "orionis --version" in code and "--help" in code
            tool = code.startswith("uv tool")
            if not (pinned_wizard or version_help or tool):
                continue
            cwd = base / ("pinned" if pinned_wizard else "persistent")
            cwd.mkdir(exist_ok=True)
            good = []
            bad = []
            for i, line in enumerate(code.splitlines()):
                args = argv(line)
                log = work / f"wizard-{locale}-{b.ordinal}-{i}.log"
                try:
                    if "new" in args and "--help" not in args:
                        _, answers = terminal(args, cwd, env, work, "wizard", log)
                        good.append(
                            f"Asistente interactivo, {answers} pulsaciones de Enter; "
                            + generated(cwd, args, env)
                        )
                    else:
                        msg = require(args, cwd, env, timeout=360, log=log)
                        if "--help" in args:
                            assert all(
                                v in msg
                                for v in (
                                    "--stack",
                                    "--database",
                                    "--storage",
                                    "--no-interaction",
                                )
                            )
                            detail = "ayuda confirma stack, database, storage y no-interaction"
                        elif "--version" in args:
                            assert re.search(r"\d+\.\d+\.\d+", msg)
                            detail = msg.strip()[-100:]
                        elif args[1:3] == ["tool", "install"]:
                            assert (
                                Path(env["UV_TOOL_BIN_DIR"]) / "orionis.exe"
                            ).is_file()
                            detail = "ejecutable instalado en UV_TOOL_BIN_DIR temporal"
                        else:
                            detail = msg.strip().splitlines()[-1]
                        good.append(line + " → " + detail)
                except Exception as err:
                    bad.append(f"{line}: {type(err).__name__}: {err}")
            rows.append(
                b.result(
                    "parcial" if good and bad else "bloqueado" if bad else "ejecutado",
                    " | ".join(good) or "Invocación literal en directorio temporal.",
                    " | ".join(bad),
                )
            )
            print(b.page, b.ordinal, rows[-1]["estado"], flush=True)
            save(work / f"wizard-{locale}.tsv", rows)
    return rows


if __name__ == "__main__":
    import sys

    work = Path(sys.argv[1]).resolve()
    with ThreadPoolExecutor(max_workers=2) as ex:
        list(ex.map(wizard, [(x, work) for x in ("en", "es")]))
