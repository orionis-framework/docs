"""Reunir las pasadas web por página y ordinal, comprobando el hash del literal."""

import argparse
from collections import Counter
from pathlib import Path

from comun_otros import HERE, read, save, seleccionar


def merge(files, target, complete):
    blocks = {(b.page, b.ordinal): b for b in seleccionar("web")}
    merged = {}
    for source in files:
        for row in read(source):
            key = (row["página"], int(row["ordinal"]))
            if key not in blocks or row["sha256_actual"] != blocks[key].sha:
                raise ValueError(f"El literal ha cambiado en {key} ({source})")
            if row["estado"] in {"parcial", "bloqueado"} and not row["condición"]:
                raise ValueError(f"Falta una condición concreta para {key}")
            merged[key] = row
    if complete and set(merged) != set(blocks):
        raise ValueError(
            f"Faltan {len(blocks.keys() - merged.keys())} casos de la selección"
        )
    result = [merged[key] for key in blocks if key in merged]
    save(target, result)
    print(len(result), Counter(r["estado"] for r in result))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", nargs="+", type=Path)
    p.add_argument("--output", type=Path, default=HERE / "web.tsv")
    p.add_argument("--require-complete", action="store_true")
    a = p.parse_args()
    merge(a.files, a.output, a.require_complete)
