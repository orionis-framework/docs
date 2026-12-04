"""Compare the Python inventory and changed non-Python examples with a completed local build."""

from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
from html import unescape
import re

from comun_otros import AUDIT, DOCS, HERE, ROOT, read


@dataclass(frozen=True)
class Fence:
    ordinal: int
    line: int
    language: str
    code: str

    @property
    def sha(self):
        return hashlib.sha256(self.code.encode()).hexdigest()


OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})([^\n]*)\n?$")
PYTHON = {"py", "python"}
MAIN = re.compile(r"<main\b[^>]*>(.*?)</main>", re.S)
PRE = re.compile(r"<pre\b([^>]*)>(.*?)</pre>", re.S)
TAG = re.compile(r"<[^>]*>")
CODE_LINE = re.compile(r'<div class="code">(.*?)</div>', re.S)
COPY = re.compile(r'<button\b[^>]*\bdata-code="([^"]*)"')
LANGUAGE = re.compile(r'\bdata-language="([^"]+)"')


def fences(source):
    """Walk complete Markdown fences independently of the inventory's regular expressions."""
    lines = source.splitlines(keepends=True)
    counts = Counter()
    i = 0
    while i < len(lines):
        opening = OPEN.match(lines[i])
        i += 1
        if not opening:
            continue
        marker = opening[1]
        closer = re.compile(
            r" {0,3}" + re.escape(marker[0]) + "{" + str(len(marker)) + r",}[ \t]*\n?"
        )
        start = i
        while i < len(lines) and not closer.fullmatch(lines[i]):
            i += 1
        if i == len(lines):
            raise ValueError(f"Unclosed Markdown fence at line {start}")
        language = (opening[2].strip().split() or ["sin lenguaje"])[0]
        counts[language in PYTHON] += 1
        yield Fence(
            counts[language in PYTHON], start + 1, language, "".join(lines[start:i])
        )
        i += 1


def plain(html):
    return unescape(TAG.sub("", html))


def visible_fences(article):
    matches = list(PRE.finditer(article))
    for i, match in enumerate(matches):
        attrs, body = match.groups()
        language = LANGUAGE.search(attrs)
        if language:
            language = language[1]
        elif "data-mermaid-source" in attrs:
            language = "mermaid"
        else:
            # A literal HTML <pre> in prose is not a fenced Markdown example.
            continue
        if language in PYTHON:
            continue
        rendered_lines = CODE_LINE.findall(body)
        code = "\n".join(map(plain, rendered_lines)) if rendered_lines else plain(body)
        end = matches[i + 1].start() if i + 1 < len(matches) else len(article)
        copy = COPY.search(article, match.end(), end)
        yield language, code, unescape(copy[1]).replace("\x7f", "\n") if copy else None


PROSE = {
    "en/console/built-in-workers": "Local server handle registered with",
    "es/console/built-in-workers": "Identificador del servidor local registrado con",
    "en/environment/operations-and-reference": "Without `type_hint`, the serializer trims",
    "es/environment/operations-and-reference": "Sin `type_hint`, el serializador recorta",
    "es/getting-started/installation": "Crea dos proyectos independientes con",
}


def normalized_prose(text):
    return " ".join(text.replace("`", "").replace("’", "'").split())


def main():
    current = {}
    others = {}
    prose = {}
    for path in DOCS.rglob("*.md"):
        page = path.relative_to(DOCS).with_suffix("").as_posix()
        source = path.read_text("utf8")
        for b in fences(source):
            group = current if b.language in PYTHON else others
            group[page, b.ordinal] = b
        if page in PROSE:
            line = next(line for line in source.splitlines() if PROSE[page] in line)
            prose[page] = line.strip(" |").split(" | ")[-1]
    errors = []
    rows = read(AUDIT / "ejemplos.tsv")
    python_index = {
        (r["página"], int(r["ordinal"])): (int(r["línea"]), r["sha256_bloque"])
        for r in rows
    }
    if len(rows) != len(python_index) or current.keys() != python_index.keys():
        errors.append("Python page/ordinal keys differ or are duplicated")
    equal = 0
    for key, b in current.items():
        if python_index.get(key) == (b.line, b.sha):
            equal += 1
        else:
            errors.append(f"{key}: Python hash or source line differs")
    print(
        f"Python: {equal}/{len(rows)} hashes and first lines; {len({p for p, _ in current})} pages."
    )

    baseline = read(HERE / "iniciales.tsv")
    original = {(r["página"], int(r["ordinal"])): r["sha256_inicial"] for r in baseline}
    if len(baseline) != len(original) or others.keys() != original.keys():
        errors.append("Non-Python page/ordinal keys differ or are duplicated")
    changed = defaultdict(list)
    for (page, i), b in others.items():
        if b.sha != original.get((page, i)):
            changed[page].append(b)
    visible = copied = copy_buttons = checked_prose = 0
    for page in sorted(changed.keys() | prose.keys()):
        path = ROOT / "dist" / page / "index.html"
        article = MAIN.search(path.read_text("utf8"))[1]
        rendered = list(visible_fences(article))
        for b in changed.get(page, []):
            language, code, copy = (
                rendered[b.ordinal - 1]
                if len(rendered) >= b.ordinal
                else (None, "", None)
            )
            current_code = b.code.rstrip("\n")
            if (language, code.rstrip("\n")) == (b.language, current_code):
                visible += 1
            else:
                errors.append(
                    f"{page}:{b.line} [#{b.ordinal} {b.language}]: visible HTML differs"
                )
            if copy is not None:
                copy_buttons += 1
                if copy.rstrip("\n") == current_code:
                    copied += 1
                else:
                    errors.append(
                        f"{page}:{b.line} [#{b.ordinal} {b.language}]: copy button differs"
                    )
        if page in prose:
            if normalized_prose(prose[page]) in normalized_prose(plain(article)):
                checked_prose += 1
            else:
                errors.append(f"{page}: changed prose differs")
    print(
        f"Changed non-Python: {visible}/{sum(map(len, changed.values()))} visible in {len(changed)} pages; "
        f"{copied}/{copy_buttons} copy buttons match. Prose: {checked_prose}/{len(prose)}."
    )
    for error in errors:
        print(error)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
