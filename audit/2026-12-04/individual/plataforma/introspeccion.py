"""Run documentation examples in importable temporary modules and record inspected symbols."""

from pathlib import Path
import re, os, sys, csv, ast, subprocess, json
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[4]
TMP = Path(os.environ["ORIONIS_DOCS_PROBE_DIR"])
DOC = ROOT / "src/content/docs"
TMP.mkdir(exist_ok=True)
allrows = list(
    csv.DictReader(
        (ROOT / "audit/2026-12-04/elementos.tsv").open(encoding="utf8"), delimiter="\t"
    )
)
known = {
    r["símbolo"] for r in allrows if r["símbolo"].startswith("orionis.introspection.")
}
for lang in ("en", "es"):
    for f in sorted((DOC / lang / "utilities/introspection").glob("*.md")):
        slug = f.stem
        dest = TMP / (lang + "-" + slug)
        dest.mkdir(exist_ok=True)
        pat = r"(?ms)^```python\n(.*?)^```"
        txt = f.read_text("utf8")
        bs = list(re.finditer(pat, txt))
        pre = """from pathlib import Path
import sys,json,inspect,ast
_audit_hits={}
block=None
def started(code,offset):
    if block is None:return
    mod=code.co_filename.replace(chr(92),'/').split('/orionis/')
    if len(mod)!=2 or not mod[1].startswith("introspection/"):return
    name="orionis."+mod[1][:-3].replace("/",".")+"."+code.co_qualname
    if name.endswith(".__init__"):name=name[:-9]
    _audit_hits.setdefault(block,set()).add(name)
mon=sys.monitoring
mon.use_tool_id(mon.PROFILER_ID,"introspection page assertions")
mon.register_callback(mon.PROFILER_ID,mon.events.PY_START,started)
mon.set_events(mon.PROFILER_ID,mon.events.PY_START)
"""
        pieces = [pre]
        blocks = {}
        for i, match in enumerate(bs):
            b = match[1]
            line = txt[: match.start()].count("\n") + 2
            if re.fullmatch(
                r"(?s)(?:@\w+[\w.(), ]*\n)*(?:async )?def [\s\S]+?:\s*\.\.\.\s*",
                b.strip(),
            ):
                continue
            if (slug == "instances" or slug == "modules") and i == 1:
                rel = (
                    "app/services/report_service.py"
                    if slug == "instances"
                    else "app/plugins/catalog.py"
                )
                path = dest / rel
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_text(b, "utf8")
                continue
            try:
                tree = ast.parse(b)
            except SyntaxError as exc:
                raise SyntaxError(f"{lang}/{slug}:{line}") from exc
            names = {a.attr for a in ast.walk(tree) if isinstance(a, ast.Attribute)} | {
                a.id for a in ast.walk(tree) if isinstance(a, ast.Name)
            }
            has_assert = any(isinstance(a, ast.Assert) for a in ast.walk(tree))
            blocks[str(line)] = (names, has_assert, b)
            pieces.append("block=" + repr(str(line)) + "\n" + b + "\n")
        pieces.append(
            'block=None\nmon.set_events(mon.PROFILER_ID,0)\nPath("hits.json").write_text(json.dumps({k:sorted(v) for k,v in _audit_hits.items()}))'
        )
        file = dest / "probe.py"
        file.write_text("\n".join(pieces), "utf8")
        cp = subprocess.run(
            [sys.executable, "-X", "utf8", "-B", "probe.py"],
            cwd=dest,
            capture_output=True,
            text=True,
            encoding="utf8",
        )
        if cp.returncode:
            raise RuntimeError(f"{lang}/{slug}: {cp.stderr}")
        found = json.loads((dest / "hits.json").read_text())
        refs = defaultdict(list)
        for n, hits in found.items():
            names, ok, b = blocks[n]
            if not ok:
                continue
            for s in hits:
                name = s.split(".")[-1]
                if name in names and s in known:
                    refs[s].append(f"{lang}/utilities/introspection/{slug}:{n}")
        (dest / "refs.json").write_text(json.dumps(refs), encoding="utf8")
        print(
            lang,
            slug,
            "OK",
            sum(x[1] for x in blocks.values()),
            "blocks w/assert,",
            len(refs),
            "matches",
            flush=True,
        )
