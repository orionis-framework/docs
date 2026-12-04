"""Controlled PY_RETURN observation of native rule booleans in each published ASGI route."""

import argparse
import csv
import json
import os
from pathlib import Path
import runpy
import sys

AUDIT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_repo", type=lambda path: Path(path).resolve())
    parser.add_argument("locale", choices=("en", "es"))
    parser.add_argument("output", type=lambda path: Path(path).resolve())
    args = parser.parse_args()
    import orionis

    root = Path(orionis.__file__).resolve().parent
    keys = {}
    with (AUDIT / "elementos.tsv").open(encoding="utf-8") as handle:
        for record in csv.DictReader(handle, delimiter="\t"):
            symbol = record["símbolo"]
            if symbol.startswith("orionis.schemas.rules.") and symbol.endswith(
                ".enforce"
            ):
                rel = record["fuente"].rsplit(":", 1)[0]
                class_name, method = symbol.split(".")[-2:]
                keys[
                    (
                        os.path.normcase(str(root.parent / rel)),
                        class_name + "." + method,
                    )
                ] = symbol
    states = {symbol: set() for symbol in keys.values()}

    def returned(code, offset, value):
        symbol = keys.get((os.path.normcase(code.co_filename), code.co_qualname))
        if symbol is None:
            return sys.monitoring.DISABLE
        if type(value) is bool:
            states[symbol].add(value)
        if len(states[symbol]) == 2:
            return sys.monitoring.DISABLE

    monitor = sys.monitoring
    tool = monitor.PROFILER_ID
    monitor.use_tool_id(tool, "documented-validation-examples")
    try:
        monitor.register_callback(tool, monitor.events.PY_RETURN, returned)
        monitor.set_events(tool, monitor.events.PY_RETURN)
        sys.argv = [str(AUDIT / "repetir.py"), str(args.core_repo), "web", args.locale]
        runpy.run_path(str(AUDIT / "repetir.py"), run_name="__main__")
    finally:
        monitor.set_events(tool, 0)
        monitor.register_callback(tool, monitor.events.PY_RETURN, None)
        monitor.free_tool_id(tool)
    args.output.write_text(
        json.dumps({key: sorted(values) for key, values in states.items()}),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
