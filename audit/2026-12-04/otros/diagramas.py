"""Render every diagram, then join to the tag's implementation and localized witnesses."""

from collections import defaultdict
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from comun_otros import AUDIT, HERE, ROOT, read, save, seleccionar
from repetir import check_origin
import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("playwright", type=Path)
    args = parser.parse_args()
    source = check_origin(ROOT.parent / "framework")
    records = [b for b in seleccionar("operacion") if b.lang == "mermaid"]
    py = defaultdict(list)
    for r in read(AUDIT / "ejemplos.tsv"):
        py[r["página"]].append(r)
    anchors = read(HERE / "diagramas-fuentes.tsv")
    with TemporaryDirectory() as tmp:
        i = Path(tmp) / "input.json"
        o = Path(tmp) / "output.json"
        i.write_text(json.dumps([b.code for b in records], ensure_ascii=False), "utf8")
        subprocess.run(
            [
                shutil.which("node"),
                str(HERE / "render.cjs"),
                str(args.playwright.resolve()),
                str(i),
                str(o),
            ],
            cwd=ROOT,
            check=True,
            timeout=300,
        )
        observations = json.loads(o.read_text("utf8"))
    rows = []
    diagrams_by_locale = {}
    for b, r in zip(records, observations, strict=True):
        name = b.page.partition("/")[2]
        diagrams_by_locale.setdefault((name, b.ordinal), {})[b.page.split("/")[0]] = (
            r["type"],
            r["paths"],
        )
        refs = next(
            x for x in anchors if x["ruta"] == name and x["ordinal"] == str(b.ordinal)
        )
        for dest in refs["fuentes"].split(", "):
            assert (source / dest).is_file(), dest
        evidence = f"Chromium creó el SVG {r['type']} con {r['paths']} trazos/líneas. {refs['contraste']} ({refs['fuentes']})."
        if nearby := py.get(b.page):
            close = min(nearby, key=lambda x: abs(int(x["línea"]) - b.line))
            evidence += f" Véase además el bloque Python {close['ordinal']} de la misma página ({close['expediente']})."
        rows.append(b.result("ejecutado", evidence))
    assert len(diagrams_by_locale) == 87
    assert all(pair["en"] == pair["es"] for pair in diagrams_by_locale.values())
    save(HERE / "diagramas.tsv", rows)


if __name__ == "__main__":
    main()
