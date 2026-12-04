"""Read the frozen backlog and extract current localized Python blocks without rewriting them."""

import csv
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
sys.path.insert(0, str(AUDIT))
from inventario import FENCES

COLUMNS = ("página", "ordinal", "sha256_actual", "estado", "evidencia", "condición")
STATES = {"ejecutado", "declaración", "parcial", "bloqueado"}


@dataclass(frozen=True)
class Block:
    page: str
    ordinal: int
    line: int
    code: str
    sha: str
    heading: str

    def result(self, state, evidence, condition=""):
        if state not in STATES or not evidence.strip():
            raise ValueError((self.page, self.ordinal, state, evidence))
        if state in {"parcial", "bloqueado"} and not condition.strip():
            raise ValueError("Falta la condición de la parte no ejecutada")
        return dict(
            zip(
                COLUMNS,
                (self.page, self.ordinal, self.sha, state, evidence, condition),
                strict=True,
            )
        )


def read(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


@cache
def page_blocks(page):
    path = DOCS / (page + ".md")
    if not path.exists():
        path = ROOT / "src/pages" / (page + ".astro")
    source = path.read_text("utf-8")
    headings = tuple(re.finditer(r"^#{1,6} (.+)$", source, re.M))
    return tuple(
        Block(
            page,
            i,
            1 + source.count("\n", 0, m.start(1)),
            m[1],
            hashlib.sha256(m[1].encode()).hexdigest(),
            next((h[1] for h in reversed(headings) if h.start() < m.start()), ""),
        )
        for i, m in enumerate(FENCES.finditer(source), 1)
    )


def backlog(sections=None):
    for r in read(HERE / "iniciales.tsv"):
        page = r["página"]
        if sections is None or page.split("/")[1] in sections:
            yield page_blocks(page)[int(r["ordinal"]) - 1]


def save(path, rows):
    records = sorted(rows, key=lambda r: (r["página"], int(r["ordinal"])))
    if len({(r["página"], int(r["ordinal"])) for r in records}) != len(records):
        raise ValueError("Bloques duplicados")
    target = Path(path)
    temp = target.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(records)
    temp.replace(target)
