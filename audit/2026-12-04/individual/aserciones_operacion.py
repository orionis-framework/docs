"""Pair direct assertions reached by the release runner with the bilingual consumer references."""

import argparse
import ast
from collections import defaultdict
import csv
from functools import cache
from pathlib import Path
import sys

from referencias import locate
from contratos_operacion import AREAS

AUDIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIT))
from repetir import check_origin


def read(file):
    with file.open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


@cache
def assertion_source(file):
    text = file.read_text("utf-8-sig")
    source = text.splitlines()
    result = {}
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.Assert) or (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr.startswith("assert")
        ):
            expr = " ".join(
                line.strip() for line in source[node.lineno - 1 : node.end_lineno]
            )
            for line in range(node.lineno, node.end_lineno + 1):
                result.setdefault(line, expr)
    return result


def run(core):
    source = check_origin(core)
    rows = {r["símbolo"]: r for r in read(AUDIT / "elementos.tsv")}
    assertions = defaultdict(list)
    for e in read(AUDIT / "individual/casos-del-tag.tsv"):
        key = e["símbolo"]
        if key.split(".")[1] not in AREAS or e["observación"] == "llamada directa":
            continue
        p, line = e["línea"].rsplit(":", 1)
        expr = assertion_source(source / p).get(int(line))
        if not expr:
            continue
        member = key.split(".")[-1]
        rank = (
            e["observación"] == "llamada en aserción",
            p.startswith("tests/" + key.split(".")[1] + "/"),
            member.lower() in e["caso_aprobado"].split(".")[-1].lower(),
            member in expr,
            "assertEqual" in expr,
            -len(expr),
        )
        assertions[key].append((rank, e, expr))
    with (AUDIT / "individual/aserciones-operacion.tsv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("símbolo", "nivel", "evidencia", "en", "es"))
        n = 0
        for key, options in sorted(assertions.items()):
            refs = locate(rows[key], AREAS[key.split(".")[1]])
            if not refs:
                continue
            _, e, expr = max(options, key=lambda v: v[0])
            proof = f"{e['caso_aprobado']} aprobado; {e['observación']} en {e['línea']}. {expr[:350]}"
            w.writerow(
                (
                    key,
                    "aserción del tag observada y localizada en ambas guías",
                    proof,
                    *refs,
                )
            )
            n += 1
    print(n, "linked assertion witnesses")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core", type=Path)
    run(parser.parse_args().core.resolve())
