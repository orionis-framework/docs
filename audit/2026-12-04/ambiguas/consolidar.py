"""Validate the 36 reviewed decisions and publish the matching classification overlays."""

import argparse
from collections import Counter, defaultdict
import csv
from functools import cache
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent
sys.path.insert(0, str(AUDIT))
from repetir import DOCS, RELEASE, git

BATCHES = ("consola", "orm", "servicios", "soporte")
COLUMNS = (
    "símbolo",
    "superficie",
    "motivo",
    "declaración",
    "uso_en_core",
    "prueba_del_tag",
    "observación",
    "en",
    "es",
)
SOURCE_REFERENCE = re.compile(r"((?:orionis|tests)/[\w./-]+\.pyi?):([1-9]\d*)")


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write(path, records, fields):
    temp = path.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8", newline="") as f:
        table = csv.DictWriter(
            f, fieldnames=fields, delimiter="\t", lineterminator="\n"
        )
        table.writeheader()
        table.writerows(records)
    if not path.exists() or temp.read_bytes() != path.read_bytes():
        temp.replace(path)
    else:
        temp.unlink()


@cache
def tag_lines(repo, name):
    return git(repo, "show", f"{RELEASE}:{name}").decode("utf-8-sig").splitlines()


@cache
def page_lines(route):
    return (DOCS / "src/content/docs" / (route + ".md")).read_text("utf-8").splitlines()


def validate(repo, row):
    key = row["símbolo"]
    if row["superficie"] not in {"A", "B", "C", "D"} or not all(
        row[c].strip() for c in COLUMNS
    ):
        raise ValueError(f"Fila incompleta: {key}")
    for field in ("declaración", "uso_en_core", "prueba_del_tag"):
        references = SOURCE_REFERENCE.findall(row[field])
        if not references:
            raise ValueError(f"Falta fuente para {key}: {field}")
        for name, number in references:
            data = tag_lines(repo, name)
            if not (int(number) <= len(data) and data[int(number) - 1].strip()):
                raise ValueError(
                    f"{key}: no existe la línea de {field} {name}:{number}"
                )
        if field == "prueba_del_tag" and not any(
            p.startswith("tests/") for p, n in references
        ):
            raise ValueError(f"{key}: falta la referencia a las pruebas")
    routes = []
    for lang in ("en", "es"):
        route, number = row[lang].rsplit(":", 1)
        text = page_lines(route)
        if not (
            route.startswith(lang + "/")
            and text.index("---", 1) + 1 < int(number) <= len(text)
            and text[int(number) - 1].strip()
        ):
            raise ValueError(f"{key}: referencia documental inválida {row[lang]}")
        routes.append(route.removeprefix(lang + "/"))
    if routes[0] != routes[1]:
        raise ValueError(f"{key}: las traducciones señalan a capítulos diferentes")
    return routes[0]


def main(repo):
    if git(repo, "rev-parse", "v1.10.3^{commit}").decode().strip() != RELEASE:
        raise ValueError("El tag no coincide con el commit auditado")
    initial = {row["símbolo"]: row for row in read(HERE / "iniciales.tsv")}
    decisions = [row for name in BATCHES for row in read(HERE / (name + ".tsv"))]
    if (
        len(initial) != 36
        or len(decisions) != 36
        or {r["símbolo"] for r in decisions} != initial.keys()
    ):
        raise ValueError(
            "Los lotes deben contener exactamente los 36 símbolos iniciales, sin duplicados"
        )
    adjacent = read(HERE / "alternativas.tsv")
    adjacent_keys = {r["símbolo"] for r in adjacent}
    if len(adjacent_keys) != len(adjacent) or adjacent_keys & initial.keys():
        raise ValueError("Entrada de consumo repetida")
    updates = defaultdict(dict)
    for row in decisions + adjacent:
        key = row["símbolo"]
        route = validate(repo, row)
        if key in initial and row["declaración"] != initial[key]["fuente"]:
            raise ValueError(f"Cambió la declaración de {key}")
        origin = (
            initial[key]["clasificación_revisada_en"]
            if key in initial
            else "platform/superficie.tsv"
        )
        updates[origin][key] = {
            "símbolo": key,
            "superficie": row["superficie"],
            "justificación": row["motivo"],
            "página": route,
        }
    for origin, changes in updates.items():
        path = AUDIT / origin
        original = read(path)
        keys = {r["símbolo"] for r in original}
        if not (changes.keys() - keys) <= adjacent_keys:
            raise ValueError(f"No aparece el símbolo original en {origin}")
        records = [changes.get(r["símbolo"], r) for r in original]
        records.extend(changes[key] for key in sorted(changes.keys() - keys))
        write(path, records, tuple(original[0]))
    ledger = [
        {**row, "módulo": row["símbolo"].split(".")[1], "superficie_previa": "D", "commit": RELEASE}
        for row in sorted(decisions, key=lambda r: r["símbolo"])
    ]
    write(HERE / "decisiones.tsv", ledger, ("módulo", "superficie_previa", *COLUMNS, "commit"))
    print(
        "36 decisiones por superficie:",
        dict(sorted(Counter(r["superficie"] for r in decisions).items())),
    )
    print(len(adjacent), "entradas de consumo vinculadas")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_repo", type=Path)
    main(parser.parse_args().core_repo.resolve())
