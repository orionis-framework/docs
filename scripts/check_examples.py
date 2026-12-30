"""Find descriptions of public operations without a code example."""

import ast
import re
from pathlib import Path
from textwrap import dedent

FENCES = re.compile(
    r"^([ \t]*)(`{3,}|~{3,})([^\n]*)\n(.*?)^\1\2[ \t]*$",
    re.MULTILINE | re.DOTALL,
)
HEADING = re.compile(r"^(#{2,6})[ \t]+(.+)$", re.M)
CALL = re.compile(r"(?<!\w)([a-zA-Z]\w*)\s*\(")
INLINE = re.compile(r"`([^`\n]+)`")
SIGNATURE = re.compile(
    r"^[ \t]*(?:(?:async|def|await|classmethod|staticmethod)\s+)*(?:\w+\.)*([a-zA-Z]\w*)\(",
    re.M,
)
EXTERNAL = re.compile(
    r"\b(?:asyncio|time|msgspec\.json|json|JSON|Promise)\.\w+\("
    r"|(?<![.\w])(?:float|int|str|datetime|min|max|print|len|any|all)\("
    r"|\battempt\(s\)"
)
TEMPLATE_LANGS = {
    "jinja",
    "jinja2",
    "html",
    "js",
    "javascript",
    "ts",
    "typescript",
    "vue",
    "tsx",
    "svelte",
}
CLIENT_METHODS = {
    "connect",
    "stop",
    "dispose",
    "invoke",
    "stream",
    "on",
    "handle",
    "onState",
    "onError",
    "next",
    "return",
    "throw",
    "cancel",
}


def public_api(root: Path) -> tuple[set[str], set[str]]:
    """Read the installed classes, facade stubs and module functions without importing them."""
    methods = set()
    functions = set()
    for path in root.rglob("*.py*"):
        if path.suffix not in {".py", ".pyi"}:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in tree.body:
            if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef)
            ) and not node.name.startswith("_"):
                functions.add(node.name)
            if not isinstance(node, ast.ClassDef) or node.name.startswith("_"):
                continue
            functions.add(node.name)
            for member in node.body:
                if (
                    isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and not member.name.startswith("_")
                    and not any(
                        ast.unparse(deco).endswith(("property", "setter"))
                        for deco in member.decorator_list
                    )
                ):
                    methods.add(member.name)
    return methods, functions


def example_calls(language: str, source: str) -> set[str]:
    """Count calls, decorators and implemented hooks. A signature or a stub is insufficient."""
    if language in TEMPLATE_LANGS:
        code = re.sub(r"/\*.*?\*/|<!--.*?-->|\{#.*?#\}", "", source, flags=re.S)
        if language in {"js", "javascript", "ts", "typescript", "tsx"}:
            code = re.sub(r"""'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|//[^\n]*""", "", code)
        return set(CALL.findall(code))
    if language not in {"python", "py"}:
        return set()
    names = set()
    for node in ast.walk(ast.parse(dedent(source))):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                names.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                names.add(node.func.attr)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if any(
                not isinstance(stmt, ast.Pass)
                and not (
                    isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant)
                )
                for stmt in node.body
            ):
                names.add(node.name)
            for decorator in node.decorator_list:
                if isinstance(decorator, ast.Name):
                    names.add(decorator.id)
                elif isinstance(decorator, ast.Attribute):
                    names.add(decorator.attr)
    return names


def coverage(
    text: str, methods: set[str], functions: set[str], page: str = ""
) -> tuple[set[str], list[tuple[int, str, list[str]]]]:
    """Check inline references per page and declared operations within their own heading."""
    prose = FENCES.sub(lambda f: "\n" * f[0].count("\n"), text)
    sections = [(0, 0, "")] + [
        (prose.count("\n", 0, h.start()) + 1, len(h[1]), h[2])
        for h in HEADING.finditer(prose)
    ]
    if page.startswith("realtime"):
        methods = methods | CLIENT_METHODS
    catalog = methods | functions
    declared = []
    for _, _, heading in sections:
        names = set(CALL.findall(heading)) & catalog
        bare = re.fullmatch(r"`(?:\w+\.)*([a-zA-Z]\w*)`", heading)
        # Provider pages also document dynamic methods absent from Python stubs.
        # Elsewhere a bare name may denote a property or a console command.
        if bare and page.startswith("faker/reference/"):
            names.add(bare[1])
        declared.append(names)
    examples = [set() for _ in sections]
    mentioned = {
        m
        for token in INLINE.findall(prose)
        for m in CALL.findall(EXTERNAL.sub("(", token))
    } & methods
    i = 0
    for block in FENCES.finditer(text):
        line = text.count("\n", 0, block.start()) + 1
        while i + 1 < len(sections) and sections[i + 1][0] <= line:
            i += 1
        language = (block[3].strip() or "text").split()[0]
        if language in {"text", "plaintext"}:
            declared[i].update(
                set(SIGNATURE.findall(EXTERNAL.sub("(", block[4]))) & catalog
            )
        else:
            examples[i].update(example_calls(language, block[4]))
    errors = []
    for idx, (line, depth, title) in enumerate(sections):
        if not declared[idx]:
            continue
        nearby = examples[idx].copy()
        for j in range(idx + 1, len(sections)):
            if sections[j][1] <= depth:
                break
            nearby.update(examples[j])
        if declared[idx] - nearby:
            errors.append((line, title, sorted(declared[idx] - nearby)))
    section_names = set().union(*declared)
    required = mentioned | section_names
    if page == "realtime/javascript-client":
        required.update(CLIENT_METHODS)
    missing = required - set().union(*examples) - section_names
    if missing:
        errors.append((1, "page", sorted(missing)))
    return required, errors
