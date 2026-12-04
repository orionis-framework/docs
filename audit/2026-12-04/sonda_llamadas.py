"""Measure PY_START events in the Orionis process that runs each documentation check."""
import argparse
import csv
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from tempfile import NamedTemporaryFile, TemporaryDirectory

AUDIT = Path(__file__).resolve().parent
SCENARIOS = {
    "platform": ("repetir.py", "platform"),
    "data-en": ("repetir.py", "data", "en"),
    "data-es": ("repetir.py", "data", "es"),
    "web-en": ("repetir.py", "web", "en"),
    "web-es": ("repetir.py", "web", "es"),
    "faker": ("repetir.py", "faker"),
    "configuracion": ("configuracion.py",),
    "logging-en": ("logging_example.py", "en"),
    "logging-es": ("logging_example.py", "es"),
}


def definitions(package, inventory):
    """Map only concrete Python bodies present in the audited symbol inventory."""
    lookup = defaultdict(dict)
    with inventory.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            if row["clase_de_elemento"] not in {"FunctionDef", "AsyncFunctionDef", "propiedad"}:
                continue
            source = row["fuente"].rsplit(":", 1)[0]
            if not source.startswith("orionis/") or not source.endswith(".py"):
                continue
            relative = Path(source)
            module = ".".join(relative.with_suffix("").parts).removesuffix(".__init__")
            prefix = module + "."
            symbol = row["símbolo"]
            if symbol.startswith(prefix):
                file = os.path.normcase(str(package.parent / relative))
                lookup[file][symbol.removeprefix(prefix)] = symbol
    return lookup


def run_check(args):
    import orionis
    from orionis.metadata import VERSION

    if VERSION != "1.10.3":
        raise RuntimeError(f"Expected Orionis 1.10.3, got {VERSION}")
    package = Path(orionis.__file__).resolve().parent
    lookup = definitions(package, args.inventory)
    observed = set()
    python_children = 0

    def process_event(event, arguments):
        nonlocal python_children
        if event != "subprocess.Popen":
            return
        executable, command = arguments[:2]
        if executable:
            child = Path(os.fsdecode(executable)).name.casefold() == Path(sys.executable).name.casefold()
        elif isinstance(command, str):
            # Windows may leave lpApplicationName empty and quote the full executable in lpCommandLine.
            prefix = subprocess.list2cmdline([sys.executable]).casefold()
            child = command.casefold().startswith(prefix + " ") or command.casefold() == prefix
        else:
            child = bool(command) and os.path.normcase(os.fsdecode(command[0])) == os.path.normcase(sys.executable)
        if child:
            python_children += 1

    def started(code, offset):
        path = os.path.normcase(code.co_filename)
        symbol = lookup.get(path, {}).get(code.co_qualname)
        if symbol is not None:
            observed.add(symbol)
        # One entry for this exact code object suffices for this scenario.
        return sys.monitoring.DISABLE

    script, *params = SCENARIOS[args.worker]
    if script == "repetir.py":
        params.insert(0, str(args.core_repo))
    sys.argv = [str(AUDIT / script), *params]
    monitor = sys.monitoring
    tool = monitor.PROFILER_ID
    monitor.use_tool_id(tool, "orionis-docs-execution")
    sys.addaudithook(process_event)
    try:
        monitor.register_callback(tool, monitor.events.PY_START, started)
        monitor.set_events(tool, monitor.events.PY_START)
        runpy.run_path(str(AUDIT / script), run_name="__main__")
    finally:
        monitor.set_events(tool, 0)
        monitor.register_callback(tool, monitor.events.PY_START, None)
        monitor.free_tool_id(tool)

    if not observed:
        raise RuntimeError(f"No inventory symbols observed in {args.worker} from {package}")
    result = {"symbols": sorted(observed), "python_children": python_children, "package": str(package)}
    args.output.write_text(json.dumps(result), encoding="utf-8")


def collect(core_repo, output):
    """Run checks in fresh processes and publish the TSV only after all succeed."""
    with TemporaryDirectory(prefix="orionis-docs-trace-") as folder:
        root = Path(folder)
        inventory = root / "elementos.tsv"
        inventory.write_bytes((AUDIT / "elementos.tsv").read_bytes())

        def run_scenario(name):
            scratch = root / name
            scratch.mkdir()
            result = scratch / "result.json"
            command = [sys.executable, "-X", "utf8", "-B", str(Path(__file__).resolve()),
                       str(core_repo), "--worker", name, "--output", str(result),
                       "--inventory", str(inventory)]
            run = subprocess.run(command, cwd=scratch, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if run.returncode:
                raise RuntimeError(f"{name} exited {run.returncode}\n{run.stdout.decode('utf-8', errors='replace')}")
            return name, json.loads(result.read_text(encoding="utf-8"))

        by_symbol = defaultdict(list)
        packages = set()
        with ThreadPoolExecutor(max_workers=3) as pool:
            for name, result in pool.map(run_scenario, SCENARIOS):
                packages.add(result["package"])
                for symbol in result["symbols"]:
                    by_symbol[symbol].append(name)
                print(f"{name}: {len(result['symbols'])} symbols, {result['python_children']} Python subprocesses", flush=True)
        if len(packages) != 1:
            raise RuntimeError(f"Mixed package origins: {packages}")
        # Stage the complete result beside its destination for an atomic replace.
        with NamedTemporaryFile(mode="w", dir=output.parent, delete=False, encoding="utf-8",
                                newline="", suffix=".tmp") as handle:
            staged = Path(handle.name)
            writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
            writer.writerow(("símbolo", "pruebas"))
            writer.writerows((symbol, " ".join(by_symbol[symbol])) for symbol in sorted(by_symbol))
        try:
            staged.replace(output)
        finally:
            staged.unlink(missing_ok=True)
        print(f"{len(by_symbol)} distinct symbols. Loaded {packages.pop()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_repo", type=lambda path: Path(path).resolve())
    parser.add_argument("--output", type=lambda path: Path(path).resolve(), default=AUDIT / "llamadas.tsv")
    parser.add_argument("--worker", choices=SCENARIOS, help=argparse.SUPPRESS)
    parser.add_argument("--inventory", type=Path, default=AUDIT / "elementos.tsv", help=argparse.SUPPRESS)
    arguments = parser.parse_args()
    if arguments.worker:
        run_check(arguments)
    else:
        collect(arguments.core_repo, arguments.output)
