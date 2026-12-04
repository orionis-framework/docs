"""Resolve bilingual lines for a known capability, scoped to its consumer documentation."""

from functools import lru_cache
from pathlib import Path
import re

PAGES = Path(__file__).resolve().parents[3] / "src/content/docs"


@lru_cache(maxsize=None)
def lines(route):
    file = PAGES / (route + ".md")
    return file.read_text("utf-8").splitlines() if file.is_file() else []


def locate(row, sections=(), owner=None, name=None):
    parts = row["símbolo"].split(".")
    direct = {
        "Realtime.get": (
            "realtime/groups-and-deployment",
            "get(connection_id, hub=None)",
        ),
        "Cache.clear": ("cache/caching-values", "async clear() -> bool"),
        "Route.auth": ("authentication/account-recovery", "Route.auth()"),
        "IScheduleStore.config": (
            "console/scheduler-configuration",
            "config -> ConfigScheduler",
        ),
    }
    qualified = ".".join(parts[-2:])
    if parts[-2] == "Http" and parts[-1] in {
        "get",
        "query",
        "head",
        "options",
        "post",
        "put",
        "patch",
        "delete",
        "send",
    }:
        direct[qualified] = ("http-client/request-data", qualified + "(")
    if qualified in direct:
        route, literal = direct[qualified]
        return tuple(
            f"{lang}/{route}:"
            + str(
                next(
                    i
                    for i, t in enumerate(lines(lang + "/" + route), 1)
                    if literal in t
                )
            )
            for lang in ("en", "es")
        )
    name = name or parts[-1]
    owner = owner or (parts[-2] if len(parts) > 1 else "")
    common = {p[3:] for p in row.get("candidatas_en", row["pistas_en"]).split()} & {
        p[3:] for p in row.get("candidatas_es", row["pistas_es"]).split()
    }
    reviewed = row["destino_revisado"].split("#")[0]
    if reviewed:
        common.add(reviewed)
    pattern = re.compile(r"(?<![\w])" + re.escape(name) + r"(?![\w])")
    options = []
    for route in sorted(common):
        if sections and route.split("/", 1)[0] not in sections:
            continue
        refs, score = [], 0
        for locale in ("en", "es"):
            page = locale + "/" + route
            content = lines(page)
            first = content.index("---", 1) + 1 if content[:1] == ["---"] else 0
            local = [
                (
                    1
                    + (5 if owner + "." + name in ln else 0)
                    + (2 if ln.lstrip().startswith(("#", "|")) else 0)
                    + (2 if name + "(" in ln or "`" + name + "`" in ln else 0),
                    idx,
                )
                for idx, ln in enumerate(content[first:], first + 1)
                if pattern.search(ln)
            ]
            if not local:
                break
            weight, idx = max(local, key=lambda pair: (pair[0], -pair[1]))
            refs.append(f"{page}:{idx}")
            score += weight
        if len(refs) == 2:
            options.append((score + (10 if route == reviewed else 0), route, *refs))
    if options:
        return max(options, key=lambda v: (v[0], -len(v[1])))[2:]
    return ()
