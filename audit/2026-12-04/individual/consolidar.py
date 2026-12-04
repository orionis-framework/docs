"""Join individual witnesses to the frozen public backlog and validate both guide references."""

import argparse
from collections import Counter, defaultdict
import csv
from functools import cache
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
GUIDES = HERE.parents[2] / "src/content/docs"
SOURCES = (
    "limites-operacion",
    "valores",
    "fachadas",
    "posicionales",
    "aserciones-operacion",
    "plataforma",
    "datos",
    "web",
    "auth",
    "contratos-operacion",
)
FIELDS = (
    "símbolo",
    "módulo",
    "superficie",
    "fuente",
    "nivel",
    "evidencia",
    "en",
    "es",
    "ubicación_documental",
    "origen",
    "otras_comprobaciones",
)
REF = re.compile(r"(en|es)/([\w./-]+?)(?::([1-9][0-9]*))?$")


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


@cache
def body(route):
    parts = (GUIDES / (route + ".md")).read_text("utf-8").splitlines()
    first = parts.index("---", 1) + 1 if parts[:1] == ["---"] else 0
    return parts, first


def reference(ref, language):
    match = REF.fullmatch(ref)
    if not match or match[1] != language or ".." in match[2].split("/"):
        raise ValueError(f"Referencia inválida {ref}")
    route = language + "/" + match[2]
    lines, front = body(route)
    if match[3]:
        n = int(match[3])
        if not (front < n <= len(lines) and lines[n - 1].strip()):
            raise ValueError(f"Línea vacía, de cabecera o fuera del archivo: {ref}")
    return match[2]


def module(symbol):
    return (
        symbol.split(".")[1] if symbol.startswith("orionis.") else symbol.split(" ")[0]
    )


def consolidate(check_only=False):
    baseline = read(HERE / "pendientes-iniciales.tsv")
    index = {r["símbolo"]: r for r in baseline}
    if any(r["superficie"] not in {"A", "B"} for r in baseline):
        raise ValueError("El manifiesto inicial solo admite las entradas públicas A y B")
    if len(index) != len(baseline) or len(index) != 4504:
        raise ValueError(
            "El conjunto inicial debe contener las 4.504 claves distintas de este corte"
        )
    evidence = defaultdict(list)
    errors = []
    for name in SOURCES:
        if check_only and not (HERE / (name + ".tsv")).exists():
            continue
        identifiers = set()
        for row in read(HERE / (name + ".tsv")):
            key = row["símbolo"]
            if (
                key in identifiers
                or key not in index
                or not all(row[k].strip() for k in ("evidencia", "nivel", "en", "es"))
            ):
                raise ValueError(
                    f"{name}: fila duplicada, ajena al lote o incompleta: {key}"
                )
            identifiers.add(key)
            try:
                if reference(row["en"], "en") != reference(row["es"], "es"):
                    raise ValueError(
                        f"Rutas bilingües distintas: {row['en']} / {row['es']}"
                    )
            except (OSError, ValueError) as error:
                errors.append(f"{name} {key}: {error}")
            evidence[key].append((name + ".tsv", row))
    missing = sorted(index.keys() - evidence.keys())
    print(
        "Con evidencia:",
        len(evidence),
        "por comprobar:",
        len(missing),
        dict(Counter(map(module, missing))),
    )
    if errors:
        raise ValueError(
            f"{len(errors)} referencias inválidas\n" + "\n".join(errors[:30])
        )
    if check_only:
        return
    if missing:
        raise ValueError(
            "Faltan filas con evidencia. No se ha escrito el resultado consolidado."
        )
    output = HERE / "verificaciones.tsv"
    temp = output.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=FIELDS, delimiter="\t", lineterminator="\n"
        )
        writer.writeheader()
        for key, initial in sorted(index.items()):
            (file, proof), *others = evidence[key]
            writer.writerow(
                {
                    **initial,
                    "módulo": module(key),
                    **proof,
                    "ubicación_documental": " / ".join(
                        f"{lang.upper()} " + ("línea" if ":" in proof[lang] else "capítulo")
                        for lang in ("en", "es")
                    ),
                    "origen": file,
                    "otras_comprobaciones": " | ".join(
                        f"{n} ({v['nivel']})" for n, v in others
                    ),
                }
            )
    temp.replace(output)
    counts = Counter(
        (module(key), proofs[0][1]["nivel"]) for key, proofs in evidence.items()
    )
    with (HERE / "modulos.tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("módulo", "nivel_individual", "entradas"))
        writer.writerows(
            (group, level, n) for (group, level), n in sorted(counts.items())
        )
    print(
        f"{output.name}: {len(index)} filas y {sum(len(v) - 1 for v in evidence.values())} comprobaciones adicionales."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Comprueba los lotes disponibles sin escribir el inventario",
    )
    consolidate(parser.parse_args().check_only)
