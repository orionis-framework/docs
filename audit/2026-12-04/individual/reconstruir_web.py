"""Rebuild the web evidence from clean probes and the dated release test trace."""

import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import orionis


HERE = Path(__file__).resolve().parent
HEADER = ("símbolo", "nivel", "evidencia", "en", "es")
# The first witness for a symbol is kept. Each source runs independently.
PROBES = (
    "comprobar_jinja",
    "comprobar_contratos_web",
    "comprobar_valores_web",
    "comprobar_mensajes_web",
    "cotejar_aserciones_web",
    "comprobar_transporte_web",
    "comprobar_servidores_mcp",
    "comprobar_tipos_web",
    "comprobar_flujos_http",
    "comprobar_servicios_web",
)


def probe(name, *args):
    subprocess.run(
        [sys.executable, "-X", "utf8", "-B", HERE / (name + ".py"), *args], check=True
    )


def validation_rows(repository, temporary):
    observed = []
    for locale in ("en", "es"):
        path = temporary / (locale + ".json")
        probe("comprobar_reglas_web", repository, locale, path)
        observed.append(json.loads(path.read_text("utf-8")))
    slug = "validation/constraints-and-reference"
    for key in sorted(observed[0]):
        if any(run.get(key) != [False, True] for run in observed):
            continue
        method = ".".join(key.split(".")[-2:])
        evidence = (
            f"comprobar_reglas_web.py observó True y False saliendo de {method} durante el "
            "ejemplo de su controlador. El ejercicio verifica HTTP 200/422 para los modelos de las guías."
        )
        yield (
            key,
            "retornos y respuestas ASGI comprobados en EN/ES",
            evidence,
            "en/" + slug,
            "es/" + slug,
        )


def main(repository, output):
    source = Path(orionis.__file__).resolve().parents[1]
    if not (source / "tests/http").is_dir():
        raise ValueError(
            "Instale el tag completo en modo editable: se usan los casos y fixtures de tests/http."
        )
    with TemporaryDirectory(prefix="orionis-registro-web-") as directory:
        scratch = Path(directory)
        records = {row[0]: row for row in validation_rows(repository, scratch)}
        for name in PROBES:
            path = scratch / (name + ".tsv")
            args = (source, path) if name == "cotejar_aserciones_web" else (path,)
            probe(name, *args)
            with path.open(encoding="utf-8", newline="") as stream:
                for row in csv.reader(stream, delimiter="\t"):
                    if len(row) != len(HEADER) or not all(row):
                        raise ValueError(f"Fila incompleta en {name}: {row}")
                    records.setdefault(row[0], row)
        if len(records) != 991:
            raise ValueError(
                f"Se esperaban 991 comprobaciones individuales, se obtuvieron {len(records)}."
            )
        raw = scratch / "web.tsv"
        with raw.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
            writer.writerow(HEADER)
            writer.writerows(records[key] for key in sorted(records))
        probe("precisar_destinos_web", raw)
        with TemporaryDirectory(dir=output.parent, prefix=".web-") as stage:
            staging = Path(stage) / "checked.tsv"
            staging.write_bytes(raw.read_bytes())
            staging.replace(output)
        print(f"{len(records)} símbolos en {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "repository",
        type=lambda value: Path(value).resolve(),
        help="Repositorio Git local del framework que contiene el tag v1.10.3.",
    )
    parser.add_argument(
        "--output", type=lambda value: Path(value).resolve(), required=True
    )
    args = parser.parse_args()
    main(args.repository, args.output)
