"""Run independent bilingual utility examples and attribute direct calls to their asserted block."""

import ast
from collections import defaultdict
from contextlib import chdir
import csv
import hashlib
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

AUDIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIT))
from repetir import DOCS, check_origin

SOURCES = {
    "collection",
    "dot-dict",
    "freeze-thaw",
    "performance-counter",
    "sentinel",
    "std-class",
    "stringable",
    "workers",
    "collections-and-strings",
    "entities-and-structures",
    "metadata",
}
FENCE = re.compile(r"^```(?:python|py)[ \t]*\n(.*?)^```[ \t]*$", re.M | re.S)


def run():
    source = check_origin(Path(sys.argv[1]).resolve())
    with (AUDIT / "individual/pendientes-iniciales.tsv").open(encoding="utf-8") as f:
        wanted = {r["símbolo"] for r in csv.DictReader(f, delimiter="\t")}
    with (AUDIT / "elementos.tsv").open(encoding="utf-8") as f:
        rows = {r["símbolo"]: r for r in csv.DictReader(f, delimiter="\t")}
    symbols = defaultdict(dict)
    for key in wanted:
        row = rows[key]
        if not key.startswith("orionis.support."):
            continue
        file = row["fuente"].split(":")[0]
        prefix = file.removesuffix(".py").replace("/", ".") + "."
        if key.startswith(prefix):
            qname = key.removeprefix(prefix)
            if row["clase_de_elemento"] == "ClassDef":
                for name in ("__init__", "__new__"):
                    symbols[str(source / file)][qname + "." + name] = key
            else:
                symbols[str(source / file)][qname] = key
    results = defaultdict(dict)
    for loc in ("en", "es"):
        for file in sorted(
            (DOCS / "src/content/docs" / loc / "utilities").rglob("*.md")
        ):
            if file.stem not in SOURCES:
                continue
            page = (
                file.relative_to(DOCS / "src/content/docs").with_suffix("").as_posix()
            )
            text = file.read_text("utf-8")
            for block in FENCE.finditer(text):
                code = block[1]
                tree = ast.parse(code)
                if not any(isinstance(n, ast.Assert) for n in tree.body) or not any(
                    isinstance(n, (ast.Import, ast.ImportFrom)) for n in tree.body
                ):
                    continue
                first = text.count("\n", 0, block.start(1)) + 1
                filename = f"{page}:{first}"
                assertions = {
                    s
                    for a in ast.walk(tree)
                    if isinstance(a, ast.Assert)
                    for s in range(a.lineno, a.end_lineno + 1)
                }
                observed = {}

                def profile(frame, event, arg):
                    if (
                        event != "call"
                        or not frame.f_back
                        or frame.f_back.f_code.co_filename != filename
                    ):
                        return
                    key = symbols.get(frame.f_code.co_filename, {}).get(
                        frame.f_code.co_qualname
                    )
                    if key:
                        line = frame.f_back.f_lineno
                        prior = observed.get(key)
                        if prior is None or line in assertions:
                            observed[key] = line

                prior_profile = sys.getprofile()
                try:
                    sys.setprofile(profile)
                    exec(compile(code, filename, "exec"), {"__name__": "__main__"})
                finally:
                    sys.setprofile(prior_profile)
                digest = hashlib.sha256(code.encode()).hexdigest()[:12]
                for key, line in observed.items():
                    if line in assertions:
                        ref = f"{page}:{first + line - 1}"
                        results[key].setdefault(loc, (ref, digest))
    with (AUDIT / "individual/valores.tsv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("símbolo", "nivel", "evidencia", "en", "es"))
        for key, langs in sorted(results.items()):
            if set(langs) == {"en", "es"}:
                en, es = langs["en"], langs["es"]
                w.writerow(
                    (
                        key,
                        "aserción de ejemplo ejecutada EN/ES",
                        f"valores.py: llamada desde la línea de assert en los bloques {en[1]} y {es[1]}; ambas aserciones pasaron.",
                        en[0],
                        es[0],
                    )
                )
    print(
        sum(set(v) == {"en", "es"} for v in results.values()),
        "bilingual asserted symbols",
    )


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        sys.argv[1] = str(Path(sys.argv[1]).resolve())
        with chdir(temp):
            run()
