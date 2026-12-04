"""Refine page-only web references with explicit, owner-scoped evidence in the same guide."""

import argparse
import ast
from collections import defaultdict
import csv
from functools import cache
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
PAGES = HERE.parents[2] / "src/content/docs"
CODES = re.compile(r"\x60([^\x60]+)\x60")

# These receivers are introduced by the selected guide in that role. Keep their
# scope narrow: in particular, http.response is a factory; a ClientResponse is
# the result of an outbound call and is documented in a different chapter.
RECEIVERS = {
    "http/requests": {
        "IRequest Request": "request",
        "IUploadedFile UploadedFile": "upload",
        "IFormData FormData": "form",
        "IBodyStream": "request.stream",
    },
    "http/responses": {"ResponseFactory": "response"},
    "realtime/streaming-and-sse": {"ResponseFactory": "response"},
    "realtime/websocket": {"WebSocket": "socket", "WebSocketMessage": "message"},
    "realtime/groups-and-deployment": {
        "IConnectionManager ConnectionManager": "manager",
        "HubClients": "self.clients",
        "HubGroups": "self.groups",
        "RealtimeConnectionLike": "connection",
    },
    "realtime/hubs-and-methods": {"Hub": "self", "HubContext": "self.context"},
    "sessions/state-and-flash": {"ISession": "session"},
    "authentication/authorization": {
        "AuthorizationSnapshot IAuthorizationSnapshot": "snapshot",
        "IAuthManager": "Auth",
    },
    "authentication/session-authentication": {
        "AuthenticationContext IAuthenticationContext": "context",
        "IAuthManager": "Auth",
    },
    "authentication/policies": {"IAuthManager": "Auth"},
    "authentication/personal-access-tokens": {"IAuthManager": "Auth"},
    "cryptography/hashing/password-storage": {"IHashManager HashManager": "Hash"},
    "cryptography/encryption/encrypting-values": {"Encrypter IEncrypter": "Crypt"},
    "http/routing": {"IRouter": "Route"},
    "realtime/routing-and-lifecycle": {"IRouter": "Route"},
    "http-client/testing": {"IHttpManager HttpManager": "Http"},
    "http-client/requests": {"IHttpManager HttpManager": "Http"},
    "deployment/health-and-default-responses": {"IDefaultResponses": "pages"},
    "localization/translating-content": {"ITranslator Translator": "Lang"},
    "mcp/tools": {"McpRequest": "request"},
    "mcp/advanced-workflows": {"McpState": "state"},
}
# First cells are restricted to manually reviewed tables about the same object;
# heading names are exact in each language. Generic matches in prose are excluded.
TABLES = {
    "localization/messages-and-locales": {
        "TranslationRepository ITranslationRepository": (
            "Loader and repository integration",
            "Integrar el loader y el repositorio",
        )
    },
    "authentication/personal-access-tokens": {
        "AccessTokenRepository IAccessTokenRepository": (
            "Expiration and maintenance",
            "Vencimiento y mantenimiento",
        )
    },
    "realtime/groups-and-deployment": {
        "RealtimeConnectionLike": (
            "Implementing a connection manager",
            "Implementar un gestor de conexiones",
        )
    },
    "http/requests": {
        "IRequest Request": (
            "Request properties",
            "Propiedades de Request",
            "Synchronous helpers",
            "Helpers síncronos",
        )
    },
    "http/responses": {
        "IResponse Response": (
            "Preserve input and errors in WEB",
            "Conservar input y errores en WEB",
            "Response headers and status",
            "Cabeceras y estado de la respuesta",
            "Inspect a response",
            "Inspeccionar una respuesta",
        )
    },
    "realtime/websocket": {
        "WebSocket": ("Receive and send messages", "Leer y enviar mensajes")
    },
    "http-client/responses": {
        "ClientResponse": (
            "Return a product or handle an expected 404",
            "Devolver un producto o tratar un 404 esperado",
        )
    },
}


# An exact owner phrase and a code fragment in the same explanatory paragraph
# identify these lists, including their translated versions.
PARAGRAPH_OWNERS = {
    ("authentication/session-authentication", "Authenticatable IAuthenticatable"): (
        "Authenticatable",
        {"getAuthIdentifierName", "getAuthIdentifier", "getAuthPassword"},
    ),
    ("authentication/configuration-and-guards", "IGuard TokenGuard SessionGuard"): (
        "IGuard",
        {"name", "resolve"},
    ),
    ("localization/messages-and-locales", "ITranslationLoader TranslationLoader"): (
        "ITranslationLoader",
        {"load", "availableLocales"},
    ),
}


@cache
def body(route):
    lines = (PAGES / (route + ".md")).read_text("utf8").splitlines()
    start = lines.index("---", 1) + 1 if lines[:1] == ["---"] else 0
    heading = ""
    fence = None
    result = []
    for number, line in enumerate(lines[start:], start + 1):
        if line.startswith("\x60\x60\x60"):
            fence = line[3:].strip() if fence is None else None
            continue
        if fence is None and (match := re.match(r"^#{2,6} (.+)$", line)):
            heading = match[1]
        first = (
            line.lstrip("|").split("|", 1)[0]
            if line.startswith("|") and fence is None
            else ""
        )
        if fence in ("python", "jinja", "jinja2", "html", "django"):
            fragments = (
                (line,)
                if not line.lstrip().startswith(("from ", "import ", "#", "<!--"))
                else ()
            )
        elif fence is None:
            fragments = tuple(CODES.findall(line))
        else:
            fragments = ()
        result.append((number, line, heading, first, fragments, fence))
    return result


@cache
def typed_examples(route):
    """Index typed receivers and class attributes without sharing names across examples."""
    document = (PAGES / (route + ".md")).read_text("utf8")
    found = defaultdict(list)

    def basename(expression):
        if isinstance(expression, ast.Name):
            return expression.id
        if isinstance(expression, ast.Attribute):
            return expression.attr
        return None

    def visit(node, names, first):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # Enter a fresh lexical scope. An argument hiding an outer variable
            # must not inherit its previous type.
            inner = dict(names)
            arguments = node.args.posonlyargs + node.args.args + node.args.kwonlyargs
            for arg in arguments:
                inner[arg.arg] = basename(arg.annotation)
            for item in node.body:
                visit(item, inner, first)
            return
        if isinstance(node, ast.ClassDef):
            bases = [basename(base) for base in node.bases]
            # The configuration declaration belongs to the direct base; do
            # not treat body assignments in a nested class/method as fields.
            for child in node.body:
                if isinstance(child, (ast.Assign, ast.AnnAssign)):
                    targets = (
                        child.targets
                        if isinstance(child, ast.Assign)
                        else [child.target]
                    )
                    for target in targets:
                        if isinstance(target, ast.Name):
                            for base in bases:
                                if base:
                                    found[(base, target.id)].append(
                                        first + child.lineno
                                    )
            for child in node.body:
                visit(child, {}, first)
            return
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            annotation = (
                basename(node.annotation) if isinstance(node, ast.AnnAssign) else None
            )
            constructor = (
                basename(node.value.func) if isinstance(node.value, ast.Call) else None
            )
            for target in targets:
                if isinstance(target, ast.Name):
                    names[target.id] = annotation or constructor
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            receiver = names.get(node.value.id)
            if receiver:
                found[(receiver, node.attr)].append(first + node.lineno)
        for child in ast.iter_child_nodes(node):
            visit(child, names, first)

    # The examples are parsed, never executed. A partial snippet has no type
    # evidence and remains available to the other explicit matching rules.
    for block in re.finditer(
        r"(?ms)^\x60\x60\x60python[^\S\n]*\n(.*?)^\x60\x60\x60", document
    ):
        try:
            tree = ast.parse(block[1])
        except SyntaxError:
            continue
        offset = document.count("\n", 0, block.start(1))
        visit(tree, {}, offset)
    return found


def resolve(symbol, route):
    slug = route.partition("/")[2]
    parts = symbol.split(".")
    if symbol.startswith("Jinja "):
        identifier = re.escape(symbol.split(" ", 1)[1])
        definition = re.compile(
            r"(?<![\w])" + identifier + r"(?:\s*\(|(?=[:\s]*$)|(?=:))"
        )
        return next(
            (
                n
                for n, line, *_ in body(route)
                if line.startswith("### ") and definition.search(line[4:])
            ),
            None,
        )
    if len(parts) < 3:
        return None
    owner, name = parts[-2:]
    member = re.escape(name)
    table_headings = set()
    for owners, headings in TABLES.get(slug, {}).items():
        if owner in owners.split():
            table_headings.update(headings)
    names = [owner] if owner[:1].isupper() else []
    for owners, receivers in RECEIVERS.get(slug, {}).items():
        if owner in owners.split():
            names.extend(receivers.split())
    receivers = (
        re.compile(
            r"(?<![\w.])(?:"
            + "|".join(map(re.escape, names))
            + r")\."
            + member
            + r"(?!\w)"
        )
        if names
        else None
    )
    rule = (
        symbol.startswith("orionis.schemas.rules.")
        and name == "enforce"
        and slug == "validation/constraints-and-reference"
    )
    child = re.compile(r"(?:await\s+)?" + member + r"(?:$|\s*[:(])")
    type_line = (
        re.compile(r"(?<!\w)" + member + r"(?=\s*\(|\s*$)")
        if name[0].isupper() and not owner[0].isupper()
        else None
    )
    candidates = []
    if owner[:1].isupper():
        declared = {owner}
        if owner.startswith("I") and owner[1:2].isupper():
            declared.add(owner[1:])
        for typed_owner in declared:
            candidates.extend(
                (1, n) for n in typed_examples(route).get((typed_owner, name), ())
            )
    for number, line, heading, first, fragments, fence in body(route):
        if rule and line == "### " + owner:
            return number
        if heading in table_headings and first:
            if any(child.match(c.strip()) for c in CODES.findall(first)):
                candidates.append((0, number))
        for (chapter, owners), (documented, members) in PARAGRAPH_OWNERS.items():
            if (
                chapter == slug
                and owner in owners.split()
                and name in members
                and documented in fragments
                and any(child.match(c) for c in fragments)
            ):
                candidates.append((0, number))
        if receivers and any(receivers.search(c) for c in fragments):
            candidates.append((1 if first else 2, number))
        # Only isolated inline type names or constructor calls represent the
        # type itself. A type appearing as a parameter in an unrelated API
        # or as part of a qualified name is left at chapter granularity.
        if (
            type_line
            and fence is None
            and any(c == name or re.match(r"^" + member + r"\(", c) for c in fragments)
        ):
            candidates.append((3, number))
    return min(candidates)[1] if candidates else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tsv", type=Path, nargs="?", default=HERE / "web.tsv")
    path = parser.parse_args().tsv.resolve()
    with path.open(encoding="utf8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        fields = reader.fieldnames
        rows = list(reader)
    updated = [0, 0]
    changed_rows = 0
    for row in rows:
        changed = False
        for i, lang in enumerate(("en", "es")):
            route = row[lang]
            if ":" in route:
                continue
            number = resolve(row["símbolo"], route)
            if number:
                row[lang] = f"{route}:{number}"
                updated[i] += 1
                changed = True
        changed_rows += changed
    if changed_rows:
        temporary = None
        try:
            with NamedTemporaryFile(
                "w", encoding="utf8", newline="", dir=path.parent, delete=False
            ) as stream:
                temporary = Path(stream.name)
                writer = csv.DictWriter(
                    stream, fields, delimiter="\t", lineterminator="\n"
                )
                writer.writeheader()
                writer.writerows(rows)
            os.replace(temporary, path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    print(
        f"{changed_rows} filas con destinos más precisos. EN {updated[0]}, ES {updated[1]}."
    )


if __name__ == "__main__":
    main()
