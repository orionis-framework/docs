"""Select direct assertion witnesses from the release suites and their bilingual guide."""

import argparse
import ast
from collections import defaultdict
import csv
from functools import cache
from pathlib import Path
import re

from comprobar_valores_web import AUDIT, PAGES, Results


@cache
def assertions(core, rel):
    tree = ast.parse((core / rel).read_text("utf-8-sig"))
    result = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            comparison = node.test
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr.startswith("assert")
        ):
            comparison = node
        else:
            continue
        result.append((node.lineno, node.end_lineno, ast.unparse(comparison)))
    return result


AREAS = {
    "auth": "authentication/configuration-and-guards authentication/session-authentication authentication/personal-access-tokens authentication/authorization authentication/policies authentication/middleware authentication/account-recovery",
    "http": "http/requests http/responses http/controllers http/middleware http/routing http/exceptions http-client/responses http-client/requests http-client/testing http-client/runtime realtime/websocket realtime/streaming-and-sse",
    "mcp": "mcp/servers-and-routes mcp/tools mcp/advanced-workflows mcp/prompts mcp/resources mcp/responses-and-content",
    "realtime": "realtime/hubs-and-methods realtime/groups-and-deployment realtime/protocol-and-streaming realtime/websocket",
    "localization": "localization/translating-content localization/messages-and-locales",
    "hashing": "cryptography/hashing/password-storage",
    "encrypter": "cryptography/encryption/encrypting-values",
    "session": "sessions/state-and-flash sessions/stores-and-concurrency",
    "view": "views/providers-and-extensions views/rendering-templates",
    "schemas": "validation/declaring-schemas validation/constraints-and-reference validation/application-rules validation/validation-and-errors",
}


@cache
def page_lines(tag, slug):
    return (PAGES / tag / (slug + ".md")).read_text("utf-8").splitlines()


def references(symbol, pages):
    member = symbol.split(".")[-1]
    owner = symbol.split(".")[-2] if member[0].islower() else member
    if owner == "PasswordBroker":
        slug = "authentication/account-recovery"
        found = []
        for tag in ["en", "es"]:
            for nr, line in enumerate(page_lines(tag, slug), 1):
                if "PasswordBroker." + member + "(" in line or re.match(
                    r"^\| `" + re.escape(member) + r"\(", line
                ):
                    found.append(f"{tag}/{slug}:{nr}")
                    break
        if len(found) == 2:
            return found
        return ["en/" + slug, "es/" + slug]
    if owner == "HubClients":
        slug = "realtime/groups-and-deployment"
        refs = []
        for tag in ("en", "es"):
            for number, line in enumerate(page_lines(tag, slug), 1):
                if (
                    "self.clients." + member + "(" in line
                    or "self.clients." + member + "`" in line
                ):
                    refs.append(f"{tag}/{slug}:{number}")
                    break
            else:
                refs.append(f"{tag}/{slug}")
        return refs
    exact = re.compile(r"(?<!\w)" + re.escape(member) + r"(?!\w)")
    for slug in pages:
        refs = []
        for tag in ["en", "es"]:
            lines = page_lines(tag, slug)
            all_text = "\n".join(lines)
            if owner not in all_text:
                break
            hits = [
                (-int(owner in line), -int("`" in line), i)
                for i, line in enumerate(lines, 1)
                if i > 6
                and exact.search(line)
                and not line.strip().startswith(("from ", "import "))
            ]
            if not hits:
                break
            precise = [
                i
                for score, formatting, i in hits
                if member == owner
                and owner + "(" in lines[i - 1]
                or owner + "." + member in lines[i - 1]
            ]
            refs.append(f"{tag}/{slug}:{precise[0]}" if precise else f"{tag}/{slug}")
        if len(refs) == 2:
            return refs


def run(core, output):
    result = Results()
    file = AUDIT / "build/superficie.tsv"
    with file.open(encoding="utf-8") as f:
        slugs = {r["símbolo"]: r["página"] for r in csv.DictReader(f, delimiter="\t")}
    with (AUDIT / "individual/casos-del-tag.tsv").open(encoding="utf-8") as f:
        traces = list(csv.DictReader(f, delimiter="\t"))
    records = defaultdict(list)
    for r in traces:
        key = r["símbolo"]
        if (
            key not in result.candidates
            or not key.startswith("orionis.")
            or key.split(".")[1] not in AREAS
        ):
            continue
        if r["observación"] == "llamada directa":
            continue
        case = r["caso_aprobado"]
        if any(
            skip in case.lower()
            for skip in [
                "reexport",
                "publicexport",
                "publicpackage",
                "annotation",
                "importsurface",
                "contractsignature",
            ]
        ):
            continue
        rel, sep, number = r["línea"].rpartition(":")
        if not sep or not number.isdigit():
            continue
        member = key.split(".")[-1]
        for start, end, claim in assertions(core, rel):
            if not start <= int(number) <= end:
                continue
            if not re.search(r"(?<!\w)" + re.escape(member) + r"(?!\w)", claim):
                continue
            if r["observación"] == "llamada en aserción" and not re.search(
                r"\b" + re.escape(member) + r"\(", claim
            ):
                continue
            if any(
                s in claim for s in ["__all__", "getattr(", "callable(", "hasattr("]
            ):
                continue
            if len(claim) > 270:
                continue
            score = (
                0 if r["observación"] == "llamada en aserción" else 1,
                len(claim),
                case,
            )
            records[key].append((score, case, rel, start, claim))
    with output.open("w", encoding="utf-8", newline="") as handle:
        wr = csv.writer(handle, delimiter="\t", lineterminator="\n")
        total = 0
        for key, options in sorted(records.items()):
            pages = ([slugs[key]] if key in slugs else []) + AREAS[
                key.split(".")[1]
            ].split()
            refs = references(key, dict.fromkeys(pages))
            if not refs:
                continue
            _, case, rel, line, claim = min(options)
            evidence = f"El caso {case} pasó en la etiqueta. Aserción observada en {rel}:{line}: {claim}."
            wr.writerow(
                (key, "aserción localizada en caso aprobado del tag", evidence, *refs)
            )
            total += 1
    print(total, "aserciones con test y destinos bilingües")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.core, args.output)
