"""Load only the blocks from the frozen cohort that had previous evidence."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ejecucion"))
from comun import AUDIT, DOCS, ROOT, Block, page_blocks, read, save  # noqa: F401


def bloques(modulos):
    for row in read(HERE / "iniciales.tsv"):
        page = row["página"]
        if page.split("/")[1] in modulos:
            yield page_blocks(page)[int(row["ordinal"]) - 1]
