"""Exercise the registered CLI positional declarations and compare requiredness with both guides."""

import argparse
from contextlib import redirect_stderr
import csv
from io import StringIO
from pathlib import Path
import re
import sys

from referencias import lines

AUDIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIT))
from repetir import check_origin


def reference(row, signature, arg):
    for slug in sorted(
        {r[3:] for r in row.get("candidatas_en", row["pistas_en"]).split() if "/console/built-in-" in r}
    ):
        refs = []
        for lang in ("en", "es"):
            heading = None
            body = lines(lang + "/" + slug)
            for i, line in enumerate(body):
                title = re.match(r"^(#{1,6}) (.*)", line)
                if title:
                    if heading and len(title[1]) <= heading:
                        heading = None
                    if re.search(
                        r"(?<![\w:-])" + re.escape(signature) + r"(?![\w:-])", title[2]
                    ):
                        heading = len(title[1])
                if (
                    heading
                    and line.startswith("|")
                    and re.search(r"`(?:<?)" + re.escape(arg) + r"(?:>?)`", line)
                ):
                    refs.append((f"{lang}/{slug}:{i + 1}", line))
                    break
        if len(refs) == 2:
            return refs
    return []


def main():
    check_origin(Path(sys.argv[1]).resolve())
    from orionis.console.core.commands import CORE_COMMANDS

    with (AUDIT / "individual/pendientes-iniciales.tsv").open(encoding="utf-8") as f:
        wanted = {r["símbolo"] for r in csv.DictReader(f, delimiter="\t")}
    with (AUDIT / "elementos.tsv").open(encoding="utf-8") as f:
        rows = {r["símbolo"]: r for r in csv.DictReader(f, delimiter="\t")}
    results = []
    for cmd in CORE_COMMANDS:
        for argument in cmd.arguments or ():
            flags = argument.name_or_flags
            name = flags if isinstance(flags, str) else flags[0]
            key = f"reactor {cmd.signature} {name}"
            if key not in wanted:
                continue
            parser = argparse.ArgumentParser(add_help=False)
            argument.addToParser(parser)
            value = getattr(parser.parse_args(["audit-example"]), name)
            expected = ["audit-example"] if argument.nargs == "*" else "audit-example"
            assert value == expected
            try:
                with redirect_stderr(StringIO()):
                    missing = getattr(parser.parse_args([]), name)
                assert argument.nargs in ("?", "*")
                status = f"omitirlo produjo {missing!r}"
                required = False
            except SystemExit as exc:
                assert exc.code == 2 and argument.nargs is None
                status = "omitirlo produjo código 2"
                required = True
            refs = reference(rows[key], cmd.signature, name)
            if len(refs) != 2:
                print("Revisar referencias:", key)
                continue
            for pos, (_, line) in enumerate(refs):
                terms = (("required", "obligator"), ("optional", "opcional"))[
                    not required
                ]
                if terms[pos] not in line.lower():
                    raise AssertionError((key, line))
            proof = f"CORE_COMMANDS → {cmd.__name__}.arguments → Argument.addToParser. argparse devolvió {expected!r}; {status}."
            results.append(
                (
                    key,
                    "argumento posicional comprobado en argparse",
                    proof,
                    refs[0][0],
                    refs[1][0],
                )
            )
    with (AUDIT / "individual/posicionales.tsv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("símbolo", "nivel", "evidencia", "en", "es"))
        w.writerows(results)
    print(len(results), "positional arguments checked")


if __name__ == "__main__":
    main()
