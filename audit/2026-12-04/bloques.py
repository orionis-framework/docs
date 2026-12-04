"""Inventory and verify the release's non-Python fences."""
import argparse
import csv
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import shutil
import subprocess
from xml.etree import ElementTree

from repetir import DOCS

FENCE = re.compile(r"^( {0,3})(`{3,}|~{3,})([^\n]*)\n(.*?)^ {0,3}\2[ \t]*$", re.S | re.M)
OUT = Path(__file__).resolve().parent / "otros-bloques.tsv"


def inspect_block(item, bash):
    language, code = item
    if language == "json":
        json.loads(code)
        return "JSON válido", ""
    if language == "xml":
        ElementTree.fromstring(code)
        return "XML bien formado", ""
    if language in {"bash", "sh", "shell"} and bash:
        # Parse the snippet as a standalone POSIX-style command list; never execute its commands.
        proc = subprocess.run([bash, "--noprofile", "--norc", "-n"], input=code, text=True,
                              encoding="utf-8", errors="replace", capture_output=True, timeout=12)
        if proc.returncode:
            return "requiere contexto de shell", proc.stderr.strip().splitlines()[0]
        return "bash -n", ""
    if language == "text":
        return "formato textual, sin ejecución atribuida", ""
    return "inspección en la página, consultar ficha del módulo", ""


def main():
    # The frozen initial syntax observations remain associated with their original hashes.
    # The per-language runners check current source and produce the individual observations.
    import runpy
    import sys
    audit_folder = Path(__file__).resolve().parent / "otros"
    if (audit_folder / "iniciales.tsv").exists():
        sys.path.insert(0, str(audit_folder))
        runpy.run_path(str(audit_folder / "consolidar.py"), run_name="__main__")
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bash", default=shutil.which("bash"), help="POSIX-compatible Bash executable")
    args = parser.parse_args()
    rows = []
    for file in sorted((DOCS / "src/content/docs").rglob("*.md")):
        src = file.read_text("utf-8")
        page = file.relative_to(DOCS / "src/content/docs").with_suffix("").as_posix()
        for match in FENCE.finditer(src):
            lang = (match[3].strip().split() or ["sin lenguaje"])[0]
            if lang not in {"py", "python"}:
                rows.append((page, src.count("\n", 0, match.start(4)) + 1, lang, match[4]))
    with ThreadPoolExecutor(max_workers=6) as pool:
        unique = list(dict.fromkeys((lang, code) for _, _, lang, code in rows))
        results = dict(zip(unique, pool.map(lambda item: inspect_block(item, args.bash), unique)))
    with OUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(("página", "línea", "lenguaje", "sha256_bloque", "comprobación", "detalle"))
        for page, line, lang, code in rows:
            writer.writerow((page, line, lang, hashlib.sha256(code.encode()).hexdigest(), *results[lang, code]))
    print(f"{len(rows)} non-Python fences catalogued")


if __name__ == "__main__":
    main()

