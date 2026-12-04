"""Compare the Orionis static catalog and the installed regional Faker providers."""

import ast
from collections import defaultdict
from functools import cache
import inspect
import re

from faker import Faker
from faker.config import AVAILABLE_LOCALES

from datos_firmas import (
    load_tree,
    native_shape_check,
    parse_header,
    print_header,
    signature_shape,
)


@cache
def native(locale):
    from comprobar_faker import native_aliases

    backend = Faker(locale)
    return backend, native_aliases(backend)


@cache
def stub(core):
    path = core / "orionis/orm/factories/fake.pyi"
    cls = next(
        n
        for n in load_tree(path).body
        if isinstance(n, ast.ClassDef) and n.name == "_ProviderMethods"
    )
    members = defaultdict(list)
    for n in cls.body:
        if isinstance(n, ast.FunctionDef):
            members[n.name].append(n)
    return members


@cache
def locale_matches(code):
    _, node = parse_header(code)
    matches = []
    for loc in AVAILABLE_LOCALES:
        backend, aliases = native(loc)
        native_name = aliases.get(node.name)
        if native_name and native_shape_check(node, getattr(backend, native_name)):
            matches.append(loc)
    return tuple(matches)


def catalog(b, core):
    code = b.code.strip()
    if code.startswith("def "):
        lines = print_header(code)
        functions = [parse_header(line)[1] for line in lines]
        name = functions[0].name
        members = stub(core)[name]
        assert [signature_shape(f) for f in functions] == [
            signature_shape(f) for f in members
        ], (name, lines, [ast.unparse(f.args) for f in members])
        return b.result(
            "declaración",
            f"Las {len(members)} firma(s) de {name} coinciden en orden, parámetros, tipos, predeterminados y retorno con orionis/orm/factories/fake.pyi:{members[0].lineno} (_ProviderMethods).",
        )
    _, fn = parse_header(code)
    caption = b.before.rstrip().splitlines()[-1]
    locales = re.findall(r"\x60([\w]+)\x60", caption)
    assert locales, (b.page, b.ordinal, caption)
    if re.search("signature for|Firma real para", caption):
        backend, aliases = native(locales[0])
        method = getattr(backend, aliases[fn.name])
        assert native_shape_check(fn, method), (
            fn.name,
            locales[0],
            inspect.signature(method),
        )
        return b.result(
            "declaración",
            f"Faker({locales[0]}).{aliases[fn.name]}: inspect.signature confirmó {len(fn.args.posonlyargs) + len(fn.args.args) + len(fn.args.kwonlyargs) + bool(fn.args.vararg) + bool(fn.args.kwarg)} parámetros con nombre, clase, tipo y defaults, y la anotación de retorno ({method.__module__}).",
        )
    matches = locale_matches(code)
    more = re.search(r"(?:and (\d+) more|y (\d+) más)", caption)
    n = len(locales) + (int(more[1] or more[2]) if more else 0)
    assert n == len(matches) and set(locales) <= set(matches), (
        fn.name,
        caption,
        len(matches),
        matches,
    )
    return b.result(
        "declaración",
        f"De {len(AVAILABLE_LOCALES)} locales de Faker, {len(matches)} comparten esta firma de {fn.name}, incluidos {', '.join(locales)}. Comprobados los parámetros, sus tipos y predeterminados, y el retorno.",
    )
