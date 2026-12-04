"""Structural and runtime comparison of call signatures, including overloads."""

import ast
from datetime import date
from functools import cache
import inspect
import re


def normalized(node):
    if node is None:
        return None
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        try:
            node = ast.parse(node.value, mode="eval").body
        except SyntaxError:
            pass
    # The relation modules disambiguate Model by qualifying it with _orm.
    result = ast.unparse(node).replace("_orm.Model", "Model")
    for alias, public in (
        ("schema_module.Schema", "Schema"),
        ("metaclass_module.ModelMetadata", "ModelMetadata"),
        ("column_module.ColumnDefinition", "ColumnDefinition"),
    ):
        result = result.replace(alias, public)
    if isinstance(node, ast.TypeVar) and node.bound is not None:
        result = node.name + ": " + normalized(node.bound)
    return result


def parse_header(text):
    text = text.strip().removesuffix(":")
    match = re.match(r"^(?:(async) )?(?:def )?(?:(\w+)\.)?(\w+)(.*)", text, re.S)
    asynchronous, owner, name, tail = match.groups()
    prefix = "async " if asynchronous else ""
    node = ast.parse(f"{prefix}def {name}{tail}:\n    pass").body[0]
    return owner, node


def signature_shape(node):
    args = node.args
    p = []
    positional = [*args.posonlyargs, *args.args]
    defaults = [None] * (len(positional) - len(args.defaults)) + args.defaults
    for i, (a, d) in enumerate(zip(positional, defaults, strict=True)):
        if i == 0 and a.arg in ("self", "cls"):
            continue
        p.append(
            (
                a.arg,
                "/" if i < len(args.posonlyargs) else "pos",
                normalized(a.annotation),
                ast.unparse(d) if d is not None else None,
            )
        )
    if args.vararg:
        p.append((args.vararg.arg, "*", normalized(args.vararg.annotation), None))
    for a, d in zip(args.kwonlyargs, args.kw_defaults, strict=True):
        p.append(
            (
                a.arg,
                "kw",
                normalized(a.annotation),
                ast.unparse(d) if d is not None else None,
            )
        )
    if args.kwarg:
        p.append((args.kwarg.arg, "**", normalized(args.kwarg.annotation), None))
    return (
        isinstance(node, ast.AsyncFunctionDef),
        tuple(normalized(a) for a in node.type_params),
        tuple(p),
        normalized(node.returns),
    )


@cache
def load_tree(path):
    return ast.parse(path.read_text(encoding="utf-8-sig"))


def print_header(head):
    # A text block may wrap one signature over several lines.
    blocks = []
    lines = []
    balance = 0
    for line in head.strip().splitlines():
        lines.append(line.strip())
        balance += line.count("(") - line.count(")")
        if balance == 0:
            blocks.append(" ".join(lines))
            lines = []
    assert not lines
    return blocks


def canonical_ann(value):
    if value is inspect.Signature.empty:
        return None
    text = value if isinstance(value, str) else inspect.formatannotation(value)
    return normalized(ast.parse(text, mode="eval").body)


def document_default(text):
    if text is None:
        return inspect.Signature.empty
    if text == "datetime.date.today()":
        return date.today()
    if text == "str":
        return str
    return ast.literal_eval(text)


def native_shape_check(node, method):
    doc = signature_shape(node)
    s = inspect.signature(method)
    kind = {
        inspect.Parameter.POSITIONAL_ONLY: "/",
        inspect.Parameter.POSITIONAL_OR_KEYWORD: "pos",
        inspect.Parameter.KEYWORD_ONLY: "kw",
        inspect.Parameter.VAR_POSITIONAL: "*",
        inspect.Parameter.VAR_KEYWORD: "**",
    }
    if len(doc[2]) != len(s.parameters):
        return False
    for (name, k, a, d), actual in zip(doc[2], s.parameters.values(), strict=True):
        if (name, k, a, document_default(d)) != (
            actual.name,
            kind[actual.kind],
            canonical_ann(actual.annotation),
            actual.default,
        ):
            return False
    return doc[3] == canonical_ann(s.return_annotation)
