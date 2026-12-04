"""Match parameter names, kinds and defaults in documented signatures to release declarations."""
import argparse
import ast
from collections import defaultdict
import csv
from functools import lru_cache
from pathlib import Path
import re

from repetir import DOCS, check_origin

OUT = Path(__file__).resolve().parent
DEF = (ast.FunctionDef, ast.AsyncFunctionDef)
SIGNATURE = re.compile(r"^(?:async\s+)?(?:def\s+)?(?:(?P<owner>[A-Z]\w*)\.)?(?P<name>[A-Za-z_]\w*)(?P<args>\(.*?\))\s*->\s*[^\n]+$")
BLOCK = re.compile(r"^ *```text[^\n]*\n(.*?)^ *```[ \t]*$", re.S | re.M)
MISSING = object()


def heading_contexts(text):
    result = {}
    fence = ""
    heading = anchor = pending = ""
    for line_no, line in enumerate(text.splitlines(), 1):
        delimiter = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if delimiter:
            if not fence:
                fence = delimiter[1]
                result[line_no] = (heading, anchor)
            elif line.strip() == fence:
                fence = ""
        elif not fence and (marker := re.match(r'^<a id="([^"]+)"></a>', line)):
            pending = marker[1]
        elif not fence and (title := re.match(r"^#{1,6}\s+(.*)", line)):
            heading, anchor, pending = title[1], re.sub(r"[-_]", "", pending.lower()), ""
    return result


def shape(function):
    args = function.args
    named = [*args.posonlyargs, *args.args]
    defaults = [MISSING] * (len(named) - len(args.defaults)) + list(args.defaults)
    out = []
    def add(arg, kind, value=MISSING):
        if value is MISSING:
            default = "required"
        else:
            try:
                default = repr(ast.literal_eval(value))
            except (ValueError, SyntaxError):
                default = ast.unparse(value)
        out.append((arg.arg, kind, default))
    for index, (arg, default) in enumerate(zip(named, defaults)):
        if index == 0 and arg.arg in {"self", "cls"}:
            continue
        add(arg, "/" if index < len(args.posonlyargs) else "pos", default)
    if args.vararg:
        add(args.vararg, "*")
    for arg, default in zip(args.kwonlyargs, args.kw_defaults):
        add(arg, "kw", MISSING if default is None else default)
    if args.kwarg:
        add(args.kwarg, "**")
    return tuple(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_repo", type=Path)
    source = check_origin(parser.parse_args().core_repo.resolve())

    @lru_cache(maxsize=None)
    def functions(file):
        module = ast.parse((source / file).read_text("utf-8-sig"))
        return {n.lineno: n for n in ast.walk(module) if isinstance(n, DEF)}

    with (OUT / "elementos.tsv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    candidates = defaultdict(dict)
    for row in rows:
        key = row["símbolo"]
        if row["superficie"] not in {"A", "B"} or row["clase_de_elemento"] not in {"AsyncFunctionDef", "FunctionDef"}:
            continue
        file, sep, line = row["fuente"].rpartition(":")
        if not sep:
            continue
        node = functions(file).get(int(line))
        if node is None:
            continue
        owner = key.split(".")[-2]
        for p in set(row.get("candidatas_es", row["pistas_es"]).split() + row.get("candidatas_en", row["pistas_en"]).split()):
            candidates[p, node.name][key] = (shape(node), owner)
    matches = defaultdict(lambda: defaultdict(list))
    conflicts = []
    for page in sorted((DOCS / "src/content/docs").rglob("*.md")):
        route = page.relative_to(DOCS / "src/content/docs").with_suffix("").as_posix()
        text = page.read_text("utf-8")
        headings = heading_contexts(text)
        for block in BLOCK.finditer(text):
            start_line = text.count("\n", 0, block.start()) + 1
            section, anchor = headings.get(start_line, ("", ""))
            for offset, line in enumerate(block[1].splitlines()):
                m = SIGNATURE.fullmatch(line.strip())
                if not m or m["name"][0].isupper():
                    continue
                try:
                    signature = shape(ast.parse("def documented" + m["args"] + ": pass").body[0])
                except SyntaxError:
                    continue
                owner = m["owner"]
                found = candidates.get((route, m["name"]), {})
                eligible = {k: v for k, v in found.items() if v[1] == owner} if owner else {
                    k: v for k, v in found.items()
                    if anchor == (v[1] + m["name"]).lower().replace("_", "")
                    or re.search(r"\b" + re.escape(v[1] + "." + m["name"]) + r"\b", section)}
                if not eligible or (not owner and len({v[1] for v in eligible.values()}) != 1):
                    continue
                number = text.count("\n", 0, block.start(1)) + offset + 1
                loc = f"{route}:{number}"
                if len({v[0] for v in eligible.values()}) != 1:
                    continue
                for k, (actual, _) in eligible.items():
                    if signature == actual:
                        matches[k][route[:2]].append(loc)
                    else:
                        conflicts.append((loc, k, signature, actual))
    with (OUT / "firmas.tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("símbolo", "en", "es"))
        for key, langs in sorted(matches.items()):
            writer.writerow((key, " ".join(langs["en"]), " ".join(langs["es"])))
    print(f"{len(matches)} matched, {sum(bool(v['en'] and v['es']) for v in matches.values())} bilingual, {len(conflicts)} differences for inspection")
    for loc, key, doc, release in conflicts:
        print(f"{loc} {key}\n  text: {doc}\n  declaration: {release}")
    if conflicts:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

