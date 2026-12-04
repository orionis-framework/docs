"""Reproduce localized text declarations, displayed output and Reactor shell sessions on v1.10.3."""

import argparse
from collections import Counter
from pathlib import Path

from comun_otros import HERE, seleccionar, save
from plataforma_cli import shell_rows
from plataforma_firmas import verify
from plataforma_textos import other
from repetir import check_origin


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_repo", type=Path)
    parser.add_argument("--group", choices=("text", "shell", "all"), default="all")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.output is None:
        if args.group != "all":
            parser.error("--output is required when selecting one group")
        args.output = HERE / "plataforma.tsv"
    source = check_origin(args.core_repo.resolve())
    rows = []
    if args.group in ("text", "all"):
        for block in seleccionar("plataforma"):
            if block.lang != "text":
                continue
            try:
                row = other(block, source) or verify(source, block)
            except Exception as exc:
                import traceback

                frame = traceback.extract_tb(exc.__traceback__)[-1]
                row = block.result(
                    "bloqueado",
                    "Se examinó el artefacto en la etiqueta.",
                    f"{type(exc).__name__}: {exc} ({Path(frame.filename).name}:{frame.lineno} {frame.line})",
                )
            rows.append(row)
    if args.group in ("shell", "all"):
        rows.extend(shell_rows(source))
    if args.group == "all":
        required = {(b.page, b.ordinal, b.sha) for b in seleccionar("plataforma")}
        assert required == {
            (r["página"], int(r["ordinal"]), r["sha256_actual"]) for r in rows
        }
    save(args.output, rows)
    print(Counter(r["estado"] for r in rows))


if __name__ == "__main__":
    main()
