"""Cross-check documented operation contracts with actual concrete implementations of the release."""

import csv
import inspect
from functools import lru_cache
from importlib import import_module
from pathlib import Path
import sys

from comprobar_contratos_web import shape
from referencias import locate

AUDIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIT))
from repetir import check_origin

AREAS = {
    "console": ("console", "application", "exceptions", "utilities"),
    "logging": ("logging", "exceptions"),
    "support": ("utilities", "application"),
    "test": ("testing", "mcp"),
    "failure": ("exceptions", "http"),
}


def main():
    check_origin(Path(sys.argv[1]).resolve())
    with (AUDIT / "individual/pendientes-iniciales.tsv").open(encoding="utf-8") as f:
        wanted = {r["símbolo"] for r in csv.DictReader(f, delimiter="\t")}
    with (AUDIT / "elementos.tsv").open(encoding="utf-8") as f:
        rows = {r["símbolo"]: r for r in csv.DictReader(f, delimiter="\t")}
    with (AUDIT / "relaciones.tsv").open(encoding="utf-8") as f:
        pairs = {
            (r["destino"], r["entrada"])
            for r in csv.DictReader(f, delimiter="\t")
            if r["relación"] == "hereda"
        }
    pairs.update(
        {
            (
                "orionis.test.contracts.engine.ITestingEngine",
                "orionis.test.core.engine.TestingEngine",
            ),
            (
                "orionis.console.contracts.schedule.ISchedule",
                "orionis.console.tasks.schedule.Schedule",
            ),
            (
                "orionis.console.contracts.store.IScheduleStore",
                "orionis.console.tasks.store.ScheduleStore",
            ),
            (
                "orionis.console.core.contracts.reactor.IReactor",
                "orionis.console.core.reactor.Reactor",
            ),
            (
                "orionis.console.contracts.kernel.IKernelCLI",
                "orionis.console.kernel.KernelCLI",
            ),
        }
    )

    @lru_cache(maxsize=None)
    def load(key):
        pkg, _, cls = key.rpartition(".")
        return getattr(import_module(pkg), cls)

    result = {}
    for abstract, target in sorted(pairs):
        group = abstract.split(".")[1]
        if group not in AREAS or target.split(".")[1] != group:
            continue
        base, child = load(abstract), load(target)
        if not issubclass(child, base) or inspect.isabstract(child):
            continue
        names = set(base.__dict__)
        for name in sorted(names):
            if name.startswith("_"):
                continue
            decl = inspect.getattr_static(base, name)
            impl = inspect.getattr_static(child, name)
            sig = shape(decl)
            if not sig or sig != shape(impl) or impl is decl:
                continue
            form, is_async, params = sig
            for owner in (abstract, target):
                key = owner + "." + name
                if key not in wanted or key in result:
                    continue
                refs = locate(rows[key], AREAS[group], owner=child.__name__, name=name)
                if not refs:
                    continue
                proof = (
                    f"{abstract} → {target}; {name}{params}. Se cotejaron modalidad {form}, "
                    f"{'asíncrona' if is_async else 'síncrona'}, parámetros y defaults de la declaración y del cuerpo concreto."
                )
                result[key] = [
                    key,
                    "contrato e implementación cotejados por miembro",
                    proof,
                    *refs,
                ]
        for key in (abstract, target):
            if key not in wanted or key in result:
                continue
            refs = locate(rows[key], AREAS[group], name=key.split(".")[-1])
            if refs:
                abstract_methods = getattr(base, "__abstractmethods__", set())
                assert not getattr(child, "__abstractmethods__", set())
                proof = f"{target} implementa {abstract}; {len(abstract_methods)} obligaciones abstractas en el contrato y ninguna pendiente en la clase concreta."
                result[key] = [
                    key,
                    "herencia y obligaciones de implementación verificadas",
                    proof,
                    *refs,
                ]
    with (AUDIT / "individual/contratos-operacion.tsv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(("símbolo", "nivel", "evidencia", "en", "es"))
        writer.writerows(result[k] for k in sorted(result))
    print(len(result), "individual contract witnesses")


if __name__ == "__main__":
    main()
