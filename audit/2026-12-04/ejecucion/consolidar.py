"""Join the frozen 1.10.3 cohort to observations from the four replay programs."""

from collections import Counter, defaultdict
import argparse
import csv
import hashlib

from comun import HERE, STATES, page_blocks, read
from repetir import RELEASE

COHORTS = {
    "ejecucion": (
        2712,
        "432ccc6fb0c0c3060e9b55a7f0c311c78b4fe7e14972c15feb950c582c86519f",
        ("datos", "plataforma", "servicios", "web"),
    ),
    "previos": (
        3022,
        "6c71e88f2404bdd6bd6db681349ce7b18127a2b062df3e24fb5a5380344322c0",
        ("datos_validacion", "faker", "operacion", "utilidades"),
    ),
}
STATUS = ("ejecutado", "declaración", "parcial", "bloqueado")


def key(row):
    return row["página"], int(row["ordinal"])


def index(rows):
    indexed = {key(r): r for r in rows}
    if len(indexed) != len(rows):
        raise ValueError("Identificador de bloque duplicado")
    return indexed


def write(target, columns, rows):
    tmp = target.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=columns, delimiter="\t", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohorte", choices=COHORTS, default="ejecucion")
    cohort = parser.parse_args().cohorte
    count, expected_digest, batches = COHORTS[cohort]
    location = HERE.parent / cohort
    frozen = location / "iniciales.tsv"
    digest = hashlib.sha256(frozen.read_text("utf-8").encode("utf-8")).hexdigest()
    if digest != expected_digest:
        raise ValueError(
            "Cambió la lista inicial registrada antes de corregir las guías"
        )
    baseline = index(read(frozen))
    if len(baseline) != count:
        raise ValueError(f"La cohorte {cohort} debe contener {count} bloques")
    observations = index(
        [
            dict(row, expediente=batch + ".tsv")
            for batch in batches
            for row in read(location / (batch + ".tsv"))
        ]
    )
    if observations.keys() != baseline.keys():
        raise ValueError(
            (
                "Bloques ausentes o añadidos",
                sorted(observations.keys() ^ baseline.keys()),
            )
        )
    records = []
    modules = defaultdict(Counter)
    for k in sorted(baseline):
        page, ordinal = k
        block = page_blocks(page)[ordinal - 1]
        record = observations[k]
        state = record["estado"]
        if (
            record["sha256_actual"] != block.sha
            or state not in STATES
            or not record["evidencia"].strip()
            or (state in {"parcial", "bloqueado"} and not record["condición"].strip())
        ):
            raise ValueError(("Observación incompleta o huella caducada", k))
        locale, module, *_ = page.split("/")
        changed = baseline[k]["sha256_inicial"] != block.sha
        records.append(
            dict(
                módulo=module,
                **baseline[k],
                línea_actual=block.line,
                **{
                    n: record[n]
                    for n in (
                        "sha256_actual",
                        "estado",
                        "evidencia",
                        "condición",
                        "expediente",
                    )
                },
                código_corregido="sí" if changed else "",
                commit=RELEASE,
            )
        )
        totals = modules[module]
        totals[state] += 1
        totals[locale] += 1
        totals["corregidos"] += changed
    write(location / "verificaciones.tsv", records[0].keys(), records)
    summaries = [
        dict(
            módulo=k,
            en=v["en"],
            es=v["es"],
            total=v["en"] + v["es"],
            **{s: v[s] for s in STATUS},
            código_corregido=v["corregidos"],
        )
        for k, v in sorted(modules.items())
    ]
    write(location / "modulos.tsv", summaries[0].keys(), summaries)
    print(
        dict(Counter(r["estado"] for r in records)),
        "cambios de código",
        sum(r["código_corregido"] == "sí" for r in records),
    )


if __name__ == "__main__":
    main()
