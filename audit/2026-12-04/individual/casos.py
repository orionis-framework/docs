"""Collect member-level witnesses from assertions and direct calls in passing release tests."""

import argparse
import ast
from collections import defaultdict
import csv
from functools import lru_cache
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

AUDIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIT))
from repetir import check_origin, historical
from sonda_llamadas import definitions


@lru_cache(maxsize=None)
def assertion_lines(path):
    by_line = {}
    tree = ast.parse(Path(path).read_text("utf-8-sig"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            exp = node.test
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr.startswith("assert")
        ):
            exp = node
        else:
            continue
        attributes, names = set(), set()
        for child in ast.walk(exp):
            if isinstance(child, ast.Attribute) and isinstance(child.value, ast.Name):
                attributes.add((child.value.id, child.attr))
            if isinstance(child, ast.Name):
                names.add(child.id)
        for number in range(exp.lineno, exp.end_lineno + 1):
            attrs, ids = by_line.setdefault(number, (set(), set()))
            attrs.update(attributes)
            ids.update(names)
    return by_line


def trace(package, out):
    import orionis

    core = Path(orionis.__file__).resolve().parents[1]
    sys.path.insert(0, str(core))
    os.chdir(core)
    lookup = definitions(core / "orionis", AUDIT / "elementos.tsv")
    with (AUDIT / "individual/pendientes-iniciales.tsv").open(encoding="utf-8") as f:
        wanted = {r["símbolo"] for r in csv.DictReader(f, delimiter="\t")}
    classes = {}
    with (AUDIT / "elementos.tsv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row["clase_de_elemento"] == "ClassDef":
                key = row["símbolo"]
                classes[key] = key
    active = []
    cases = {}
    successes = {}
    tests = os.path.normcase(str(core / "tests")) + os.sep
    results = os.path.normcase(str(core / "orionis/test/executors/results.py"))
    mon = sys.monitoring
    tool = mon.PROFILER_ID

    @lru_cache(maxsize=None)
    def path_key(name):
        return os.path.normcase(name)

    def observe(key, kind, file, line):
        if active and key in wanted:
            ident = active[-1]
            instances = cases.setdefault(ident, {}).setdefault(key, {})
            instances.setdefault(kind, (file, line))

    def line_event(code, number):
        if not active or not (checks := assertion_lines(code.co_filename).get(number)):
            return
        frame = sys._getframe(1)
        data = frame.f_locals
        globs = frame.f_globals
        path = Path(code.co_filename).relative_to(core).as_posix()
        for name in checks[1]:
            val = data.get(name, globs.get(name))
            if isinstance(val, type):
                key = val.__module__ + "." + val.__qualname__
                if key in classes:
                    observe(key, "tipo en aserción", path, number)
        for base, attr in checks[0]:
            obj = data.get(base, globs.get(base))
            cls = obj if isinstance(obj, type) else type(obj)
            for parent in cls.__mro__:
                key = f"{parent.__module__}.{parent.__qualname__}.{attr}"
                if key in wanted:
                    observe(key, "miembro en aserción", path, number)
                    break

    def started(code, offset):
        file = path_key(code.co_filename)
        if file == results and code.co_name in {"startTest", "addSuccess", "stopTest"}:
            test = sys._getframe(1).f_locals["test"]
            ident = test.id()
            if not isinstance(ident, str) or not ident.startswith(
                "tests." + package + "."
            ):
                return
            if code.co_name == "startTest":
                active.append(ident)
            elif code.co_name == "addSuccess" and active and active[-1] == ident:
                successes[ident] = cases.get(ident, {})
            elif code.co_name == "stopTest" and active and active[-1] == ident:
                active.pop()
            return
        if file.startswith(tests) and code.co_name.startswith("test"):
            mon.set_local_events(tool, code, mon.events.LINE)
            return mon.DISABLE
        key = lookup.get(file, {}).get(code.co_qualname)
        if key is None and code.co_name == "__init__":
            key = lookup.get(file, {}).get(code.co_qualname.rsplit(".", 1)[0])
            if key is None and file.startswith(
                path_key(str(core / "orionis")) + os.sep
            ):
                module = ".".join(
                    Path(code.co_filename).relative_to(core).with_suffix("").parts
                )
                key = module + "." + code.co_qualname.rsplit(".", 1)[0]
        if key not in wanted:
            return mon.DISABLE
        if active:
            callee = sys._getframe(1)
            caller = callee.f_back
            if caller and path_key(caller.f_code.co_filename).startswith(tests):
                path = Path(caller.f_code.co_filename).relative_to(core).as_posix()
                kind = (
                    "llamada en aserción"
                    if caller.f_lineno in assertion_lines(caller.f_code.co_filename)
                    else "llamada directa"
                )
                observe(key, kind, path, caller.f_lineno)

    mon.use_tool_id(tool, "orionis-audit-cases")
    mon.register_callback(tool, mon.events.PY_START, started)
    mon.register_callback(tool, mon.events.LINE, line_event)
    mon.set_events(tool, mon.events.PY_START)
    sys.argv = [
        "reactor",
        "test",
        "--start-dir",
        "tests/" + package,
        "--no-panel",
        "--verbosity",
        "1",
    ]
    try:
        try:
            runpy.run_path(str(core / "reactor"), run_name="__main__")
        except SystemExit as exit_status:
            if exit_status.code not in (None, 0):
                raise
    finally:
        mon.set_events(tool, 0)
        mon.free_tool_id(tool)
    if not successes:
        raise RuntimeError(f"No passing case recorded for {package}")
    out.write_text(json.dumps(successes, ensure_ascii=False), encoding="utf-8")


def collect(core_repo, destination, packages):
    source = check_origin(core_repo)
    destination.mkdir(parents=True, exist_ok=True)
    context = {"__name__": "audit_env"}
    exec(
        compile(historical("app_environment"), "release_app_environment", "exec"),
        context,
    )
    env = {
        k: v
        for k, v in context["app_environment"]().items()
        if not k.startswith("ORIONIS_")
    }
    names = packages or sorted(
        p.name
        for p in (source / "tests").iterdir()
        if p.is_dir() and (source / "orionis" / p.name).is_dir()
    )
    for name in names:
        result = destination / (name + ".json")
        log = destination / (name + ".log")
        with log.open("w", encoding="utf-8") as stream:
            run = subprocess.run(
                [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-B",
                    __file__,
                    "--worker",
                    name,
                    "--output",
                    str(result),
                ],
                stdout=stream,
                stderr=subprocess.STDOUT,
                env=env,
            )
        if run.returncode:
            raise RuntimeError(
                f"{name}: {log.read_text('utf-8', errors='replace')[-1900:]}"
            )
        print(
            name, len(json.loads(result.read_text("utf-8"))), "passed tests", flush=True
        )
    merge(destination)


def merge(destination):
    rows = defaultdict(list)
    for file in sorted(destination.glob("*.json")):
        for test, observed in json.loads(file.read_text("utf-8")).items():
            for key, witnesses in observed.items():
                for label, (path, line) in witnesses.items():
                    rows[key].append((label, test, f"{path}:{line}"))
    with (AUDIT / "individual/casos-del-tag.tsv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("símbolo", "observación", "caso_aprobado", "línea"))
        for key in sorted(rows):
            for entry in sorted(set(rows[key])):
                writer.writerow((key, *entry))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-repo", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--worker")
    parser.add_argument("--packages", nargs="*")
    args = parser.parse_args()
    if args.worker:
        trace(args.worker, args.output.resolve())
    else:
        collect(args.core_repo.resolve(), args.output.resolve(), args.packages)
