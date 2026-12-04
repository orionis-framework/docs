"""Join each current fence to one observation, verifying the immutable starting cohort."""

from collections import Counter, defaultdict
import hashlib
from comun_otros import AUDIT, DOCS, HERE, page_blocks, read
from consolidar_io import write
from repetir import RELEASE

FILES = (
    "datos",
    "plataforma",
    "web",
    "diagramas",
    "entornos",
    "reactor",
    "instalacion",
    "infraestructura",
    "compose",
)
STATES = ("ejecutado", "declaración", "parcial", "bloqueado")


def main():
    frozen = HERE / "iniciales.tsv"
    assert (
        hashlib.sha256(frozen.read_text("utf8").encode()).hexdigest()
        == "9bef3552fc37be0bbaf71f5970f360648c851385b44900e4b55863e9017b4a28"
    )
    baseline = read(frozen)
    start = {(r["página"], int(r["ordinal"])): r for r in baseline}
    assert len(start) == len(baseline) == 6307
    obs = {}
    for name in FILES:
        for r in read(HERE / (name + ".tsv")):
            key = (r["página"], int(r["ordinal"]))
            if key in obs:
                raise ValueError(("Observaciones duplicadas", key))
            obs[key] = (r, name)
    for probe, route in (
        ("linux", "deployment/linux"),
        ("linux_servicios", "deployment/linux"),
        ("servidor", "deployment"),
        ("windows", "deployment/windows-server"),
    ):
        for r in read(HERE / (probe + ".tsv")):
            key = (r["página"], int(r["ordinal"]))
            prior, name = obs[key]
            assert (
                name == "infraestructura"
                or (probe == "linux_servicios" and name == "linux")
            ) and r["sha256_actual"] == prior["sha256_actual"]
            assert key[0].partition("/")[2] == route
            obs[key] = (r, probe)
    if start.keys() != obs.keys():
        raise ValueError(
            ("Diferencias frente a la cohorte", sorted(start.keys() ^ obs.keys()))
        )
    counts = defaultdict(Counter)
    rows = []
    allpages = {p for p, i in start}
    current = {
        f.relative_to(DOCS).with_suffix("").as_posix() for f in DOCS.rglob("*.md")
    }
    assert {p for p in current if page_blocks(p)} == allpages
    assert sum(len(page_blocks(page)) for page in allpages) == 6307
    for (page, n), initial in start.items():
        b = page_blocks(page)[n - 1]
        r, name = obs[page, n]
        assert b.sha == r["sha256_actual"] and b.lang == initial["lenguaje"], (page, n)
        state = r["estado"]
        assert state in STATES and r["evidencia"].strip()
        assert bool(r["condición"].strip()) == (state in {"bloqueado", "parcial"}), (
            page,
            n,
        )
        module = page.split("/")[1]
        count = counts[module]
        count[state] += 1
        count[page.split("/")[0]] += 1
        changed = b.sha != initial["sha256_inicial"]
        count["corregidos"] += int(changed)
        rows.append(
            {
                "página": page,
                "línea": b.line,
                "lenguaje": b.lang,
                "sha256_bloque": b.sha,
                "comprobación": initial["comprobación_previa"],
                "detalle": initial["detalle_previo"],
                "ordinal": n,
                "módulo": module,
                "estado": state,
                "evidencia": r["evidencia"],
                "condición": r["condición"],
                "expediente": f"otros/{name}.tsv",
                "línea_inicial": initial["línea_inicial"],
                "sha256_inicial": initial["sha256_inicial"],
                "cambió": "sí" if changed else "no",
                "commit": RELEASE,
            }
        )
    write(AUDIT / "otros-bloques.tsv", list(rows[0]), rows)
    fields = ["módulo", "en", "es", "total", *STATES, "corregidos"]
    write(
        HERE / "modulos.tsv",
        fields,
        [
            {
                "módulo": mod,
                "total": c["en"] + c["es"],
                **{k: c[k] for k in fields if k not in {"módulo", "total"}},
            }
            for mod, c in sorted(counts.items())
        ],
    )
    print(len(rows), len(counts), Counter(r["estado"] for r in rows))


if __name__ == "__main__":
    main()
