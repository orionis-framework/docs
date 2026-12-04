"""Cross-check the final per-block inventory and the untouched Python evidence."""

from collections import Counter
import hashlib

from comun_otros import AUDIT, HERE, read, page_blocks
from comun import page_blocks as py_blocks
from repetir import RELEASE


def main():
    rows = read(AUDIT / "otros-bloques.tsv")
    initial = read(HERE / "iniciales.tsv")
    counts = Counter()
    locales = Counter()
    modulos = Counter()
    key = lambda r: (r["página"], int(r["ordinal"]))
    assert len(rows) == len(set(map(key, rows))) == len(initial) == 6307
    assert set(map(key, rows)) == set(map(key, initial))
    for r in rows:
        page, ordinal = key(r)
        b = page_blocks(page)[ordinal - 1]
        assert (
            r["commit"] == RELEASE
            and int(r["línea"]) == b.line
            and r["lenguaje"] == b.lang
        )
        assert r["sha256_bloque"] == hashlib.sha256(b.code.encode()).hexdigest()
        assert r["evidencia"].strip() and (AUDIT / r["expediente"]).exists()
        counts[r["estado"]] += 1
        locales[page.split("/")[0]] += 1
        modulos[page.split("/")[1]] += 1
    assert len(modulos) == 27
    assert modulos == {r["módulo"]: int(r["total"]) for r in read(HERE / "modulos.tsv")}
    pys = read(AUDIT / "ejemplos.tsv")
    assert len(pys) == 5734
    assert Counter(r["estado_de_esta_revisión"] for r in pys) == {
        "ejecutado": 5146,
        "declaración": 588,
    }
    for r in pys:
        b = py_blocks(r["página"])[int(r["ordinal"]) - 1]
        assert r["sha256_bloque"] == b.sha and int(r["línea"]) == b.line, (
            r["página"],
            r["ordinal"],
        )
    print(
        dict(counts),
        dict(locales),
        len(modulos),
        "módulos.",
        len(pys),
        "referencias Python vigentes.",
    )


if __name__ == "__main__":
    main()
