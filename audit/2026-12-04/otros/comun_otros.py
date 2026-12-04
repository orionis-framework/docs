"""Locate the current non-Python fences using the original inventory's extractor."""

from dataclasses import dataclass
from functools import cache
import hashlib
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent
ROOT = AUDIT.parents[1]
DOCS = ROOT / "src/content/docs"
sys.path.insert(0, str(AUDIT / "ejecucion"))
from comun import Block as PythonBlock, read, save  # noqa: F401
from bloques import FENCE

WEB = {
    "authentication",
    "http",
    "http-client",
    "localization",
    "mcp",
    "realtime",
    "sessions",
    "validation",
    "views",
}
PLATFORM = {"application", "console", "environment", "testing"}
SHELL = {"bash", "sh", "shell"}


@cache
def evidence_prefixes():
    """Accept mixed separators from native and POSIX-formatted tracebacks."""
    from tempfile import gettempdir

    roots = ((Path(gettempdir()), "<TEMP>"), (Path.home(), "<HOME>"))
    prefixes = []
    for path, marker in sorted(roots, key=lambda pair: len(str(pair[0])), reverse=True):
        pattern = r"[\\/]+".join(re.escape(part) for part in path.as_posix().split("/"))
        prefixes.append(
            (
                re.compile(
                    pattern + r"(?=$|[\\/])", re.I if sys.platform == "win32" else 0
                ),
                marker,
            )
        )
    return prefixes


def portable_evidence(text):
    for pattern, marker in evidence_prefixes():
        text = pattern.sub(marker, text)
    return text


@dataclass(frozen=True)
class Block(PythonBlock):
    lang: str
    before: str
    after: str

    def result(self, state, evidence, condition=""):
        return super().result(
            state, portable_evidence(evidence), portable_evidence(condition)
        )


def owner(module, lang):
    if lang == "text":
        return "datos" if module in {"faker", "database", "orm"} else "plataforma"
    if lang == "sql" and module == "database":
        return "datos"
    if lang in {"json", "html", "jinja", "javascript", "typescript"} or (
        lang in SHELL and module in WEB
    ):
        return "web"
    if lang in SHELL and module in PLATFORM:
        return "plataforma"
    return "operacion"


@cache
def page_blocks(page):
    text = (DOCS / (page + ".md")).read_text(encoding="utf-8")
    previous_end = 0
    heading = ""
    results = []
    for m in FENCE.finditer(text):
        for h in re.finditer(r"^#{1,6} (.+)$", text[previous_end : m.start()], re.M):
            heading = h[1]
        previous_end = m.end()
        lang = (m[3].strip().split() or ["sin lenguaje"])[0]
        if lang in {"py", "python"}:
            continue
        code = m[4]
        results.append(
            Block(
                page,
                len(results) + 1,
                text.count("\n", 0, m.start(4)) + 1,
                code,
                hashlib.sha256(code.encode()).hexdigest(),
                heading,
                lang,
                text[max(m.start() - 1000, 0) : m.start()],
                text[m.end() : m.end() + 1000],
            )
        )
    return tuple(results)


def seleccionar(lote=None):
    for row in read(HERE / "iniciales.tsv"):
        if lote is None or row["lote"] == lote:
            yield page_blocks(row["página"])[int(row["ordinal"]) - 1]
