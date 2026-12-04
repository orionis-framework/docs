"""Audit the non-Python reference blocks for Orionis 1.10.3. Run datos.py ../framework."""

import argparse
import ast
from collections import Counter, defaultdict
import dataclasses
from importlib import import_module
import inspect
from pathlib import Path
import re
import sqlite3
import sys

from comun_otros import AUDIT, HERE, seleccionar, save
from datos_firmas import (
    load_tree,
    normalized,
    parse_header,
    print_header,
    signature_shape,
)
from datos_faker import catalog

sys.path.append(str(AUDIT / "previos"))
from repetir import check_origin


class Sources:
    def __init__(self, core):
        self.core = core
        self.types = defaultdict(list)
        self.functions = defaultdict(list)
        self.commands = {}
        for folder in ("orm", "database", "test", "console/commands"):
            for path in (core / "orionis" / folder).rglob("*.py"):
                for n in load_tree(path).body:
                    if isinstance(n, ast.ClassDef):
                        self.types[n.name].append((path, n))
                        for stmt in n.body:
                            if (
                                isinstance(stmt, ast.AnnAssign)
                                and isinstance(stmt.target, ast.Name)
                                and stmt.target.id == "signature"
                                and isinstance(stmt.value, ast.Constant)
                            ):
                                self.commands[stmt.value.value] = (path, n)
                    elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        self.functions[n.name].append((path, n))

    def cls(self, name):
        choices = self.types[name]
        if (
            name in {"Schema", "DateTime", "Index", "Column", "Connection", "Enum"}
            and len(choices) > 1
        ):
            choices = [
                pair
                for pair in choices
                if (
                    "orm/schema/types" in pair[0].as_posix()
                    if name in {"DateTime", "Enum"}
                    else "/database/" in pair[0].as_posix()
                )
            ]
        assert len(choices) == 1, (name, [(p.name, n.lineno) for p, n in choices])
        return choices[0]

    def module(self, path):
        return import_module(
            ".".join(path.relative_to(self.core).with_suffix("").parts)
        )

    def anchor(self, path, n):
        return f"{path.relative_to(self.core).as_posix()}:{n.lineno}"

    def method(self, owner, name):
        if owner is None:
            choices = self.functions[name]
            assert len(choices) == 1, (name, len(choices))
            return choices[0]
        path, cls = self.cls(owner)
        target = getattr(self.module(path), owner)
        for base in target.__mro__:
            if name not in vars(base):
                continue
            if base is object:
                return None
            p = Path(inspect.getsourcefile(base))
            n = next(
                n
                for n in load_tree(p).body
                if isinstance(n, ast.ClassDef) and n.name == base.__name__
            )
            for field in n.body:
                if (
                    isinstance(field, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and field.name == name
                ):
                    return p, field
            return None
        raise AttributeError(f"{owner}.{name}")


def owner_for(b, i, src):
    p = b.page.split("/")[-1]
    if p == "faker":
        return "Fake" if i <= 12 else "UniqueFake"
    if p == "connections":
        return "ConnectionManager"
    if p == "db-facade":
        return "QueryBuilder"
    if p == "query-plans":
        return None
    if p in ("query-filters", "query-writes", "query-builder", "joins-and-subqueries"):
        return (
            "JoinClause"
            if p == "joins-and-subqueries" and i >= 16
            else "RawQueryBuilder"
        )
    if p == "migrations":
        return "Migrator" if i <= 6 else None
    if p == "runtime-api":
        if i <= 19:
            return "Connection"
        if i <= 28:
            return "SQLCompiler"
        if i <= 33:
            return None
        return [
            "ThreadedEngine",
            "ThreadedConnection",
            "ThreadedTransaction",
            "ThreadedResult",
            "ThreadedWorker",
        ][i - 34]
    if p == "seeders":
        return "SeederRunner"
    if p == "schema-modifiers":
        return "ColumnDefinition" if i <= 9 else "Blueprint"
    if p == "schema":
        return "Schema"
    if p == "collections-and-pagination":
        return "ModelQueryBuilder" if i == 1 else "Paginator"
    if p == "factories":
        return "Factory"
    if p == "testing":
        return "TestCase" if i == 1 else "TestingEngine"
    if p == "schema-and-type-reference":
        return "TableDefinition" if i <= 11 else "ColumnOptions"
    if p == "column-types":
        return "Column"
    if p == "relationships":
        return "Model"
    if p == "events":
        return "Model"
    if p == "eager-loading":
        return "ModelQueryBuilder"
    if p == "scopes":
        return "Model" if i <= 2 else "ModelQueryBuilder"
    if p == "soft-deletes":
        return "SoftDeletesMixin" if i <= 3 else "ModelQueryBuilder"
    if p == "model-api":
        if i in (47, 48, 49, 50):
            return None
        if i in (41, 42):
            return "ModelMetadata"
        if i in (43, 44, 45, 46):
            return "ConnectionResolver"
        if i in (3, 51) or 33 <= i <= 40:
            return "ModelQueryBuilder"
        return "Model"
    if p == "relationship-operations":
        if i == 1:
            return "HasOneOrManyRelation"
        if i <= 4:
            return "RelationsMixin"
        if i <= 17 or i >= 37:
            return "BelongsToManyRelation"
        if i <= 24:
            return "Relation"
        if i <= 27:
            return "HasOneOrManyRelation"
        if i <= 29:
            return "HasOneRelation"
        if i <= 31:
            return "HasManyRelation"
        return "BelongsToRelation"
    return None


def signature(src, owner, line):
    named, node = parse_header(line)
    name = node.name
    constructor = name[:1].isupper()
    if constructor:
        owner = name
        name = "__init__"
    elif named:
        owner = named
    got = src.method(owner, name)
    if got is not None:
        path, real = got
        wanted = signature_shape(node)
        if node.args.args and node.args.args[0].arg in ("self", "cls"):
            assert real.args.args and node.args.args[0].arg == real.args.args[0].arg
        actual = signature_shape(real)
        # Prefer the public value of numeric defaults over private names.
        params = []
        for arg, kind, annotation, default in actual[2]:
            if default and re.fullmatch(r"_?[A-Z][A-Z_]+", default):
                default = repr(getattr(src.module(path), default))
            params.append((arg, kind, annotation, default))
        actual = (*actual[:2], tuple(params), actual[3])
        if constructor and not node.returns:
            wanted = (*wanted[:3], actual[3])
        assert wanted == actual, (owner, name, wanted, actual)
        return f"{owner + '.' if owner else ''}{name}, {len(wanted[2])} parámetros ({src.anchor(path, real)})"
    assert constructor, (owner, name)
    path, real = src.cls(owner)
    cls = getattr(src.module(path), owner)
    if not dataclasses.is_dataclass(cls):
        assert cls.__init__ is object.__init__ and not signature_shape(node)[2]
    else:
        fs = dataclasses.fields(cls)
        declared = signature_shape(node)[2]
        assert len(declared) == len(fs)
        for (arg, kind, ann, default), f in zip(declared, fs, strict=True):
            assert (arg, kind) == (f.name, "kw" if f.kw_only else "pos")
            ann_real = (
                f.type if isinstance(f.type, str) else inspect.formatannotation(f.type)
            )
            assert normalized(ast.parse(ann_real, mode="eval").body) == ann, (
                arg,
                ann,
                ann_real,
            )
            if default is None:
                assert (
                    f.default is dataclasses.MISSING
                    and f.default_factory is dataclasses.MISSING
                )
            else:
                assert f.default == ast.literal_eval(default)
    return f"{owner} constructor ({src.anchor(path, real)})"


def datafield(src, owner, node):
    path, c = src.cls(owner)
    target = getattr(src.module(path), owner)
    fs = {f.name: f for f in dataclasses.fields(target)}
    name = node.target.id
    container = next(
        base
        for base in target.__mro__
        if name in base.__dict__.get("__annotations__", {})
        or name in getattr(base, "__annotations__", {})
    )
    p = Path(inspect.getsourcefile(container))
    real_class = next(
        n
        for n in load_tree(p).body
        if isinstance(n, ast.ClassDef) and n.name == container.__name__
    )
    field = next(
        n
        for n in real_class.body
        if isinstance(n, ast.AnnAssign) and n.target.id == name
    )
    assert (normalized(node.annotation), normalized(node.value)) == (
        normalized(field.annotation),
        normalized(field.value),
    ), (owner, name, ast.unparse(node), ast.unparse(field))
    f = fs[name]
    if node.value is None:
        assert (
            f.default is dataclasses.MISSING
            and f.default_factory is dataclasses.MISSING
        )
    elif isinstance(node.value, ast.Call):
        assert f.default_factory.__name__ == node.value.keywords[0].value.id
        assert isinstance(f.default_factory(), f.default_factory)
    else:
        try:
            value = ast.literal_eval(node.value)
        except ValueError:
            value = eval(
                compile(ast.Expression(node.value), "<enum>", "eval"),
                vars(src.module(path)),
            )
        assert f.default == value
    return src.anchor(p, field)


def declared(b, i, src):
    code = b.code.strip()
    owner = owner_for(b, i, src)
    refs = []
    if code.startswith("@dataclass"):
        n = ast.parse(code).body[0]
        p, c = src.cls(n.name)
        cls = getattr(src.module(p), n.name)
        params = cls.__dataclass_params__
        for k in n.decorator_list[0].keywords:
            assert getattr(params, k.arg) is ast.literal_eval(k.value)
        assert [x.target.id for x in n.body] == [
            f.name for f in dataclasses.fields(cls)
        ]
        for f in n.body:
            datafield(src, n.name, f)
        return b.result(
            "declaración",
            f"{n.name}, {len(n.body)} campos en orden, tipos, defaults, factories y opciones del dataclass comprobados frente a {src.anchor(p, c)} y dataclasses.fields.",
        )
    if re.match(r"^\w+(?:\.\w+)?:", code):
        f = ast.parse(code).body[0]
        if isinstance(f.target, ast.Attribute):
            prop = f.target.attr
            path, actual = src.method(owner, prop)
            assert normalized(f.annotation) == normalized(actual.returns)
            cls = getattr(src.module(src.cls(owner)[0]), owner)
            assert isinstance(inspect.getattr_static(cls, prop), property)
            refs.append(
                f"{owner}.{prop} -> {normalized(f.annotation)}, descriptor property ({src.anchor(path, actual)})"
            )
        else:
            refs.append(
                f"Campo {owner}.{f.target.id}, tipo y valor inicial ({datafield(src, owner, f)})"
            )
    else:
        for line in print_header(code):
            refs.append(signature(src, owner, line))
    return b.result(
        "declaración",
        "Firma o declaración contrastada con parámetros, clases, tipos y predeterminados: "
        + ", ".join(refs)
        + ".",
    )


def command(b, src):
    cmd = b.code.strip().split()[0]
    p, c = src.commands[cmd]
    cls = getattr(src.module(p), c.name)
    parser = argparse.ArgumentParser(prog=cmd, add_help=False)
    for a in cls.arguments:
        a.addToParser(parser)
    published = set(re.findall(r"(?<!\w)(--[a-z][\w-]*|-[a-z])\b", b.code))
    options = {opt for a in parser._actions for opt in a.option_strings}
    assert published <= options, (cmd, published, options)
    assert all(
        not action.option_strings or published.intersection(action.option_strings)
        for action in parser._actions
    )
    positional = [a for a in parser._actions if not a.option_strings]
    assert all(
        re.search(r"\b" + re.escape(a.dest) + r"\b", b.code) for a in positional
    ), (cmd, positional, b.code)
    values = {a.dest: ("2" if a.type is int else "audit") for a in parser._actions}
    argv = []
    for a in positional:
        argv.append(values[a.dest])
    for a in parser._actions:
        opt = next((f for f in a.option_strings if f in published), None)
        if opt:
            argv.append(opt)
            if a.nargs != 0:
                argv.append(values[a.dest])
    parsed = parser.parse_args(argv)
    assert set(vars(parsed)) >= {a.dest for a in positional}
    return b.result(
        "declaración",
        f"{cmd}: la clase {c.name} registró las opciones en argparse y aceptó argv={argv!r}; opciones publicadas {sorted(published)} ({src.anchor(p, c)}).",
    )


def sql(b):
    db = sqlite3.connect(":memory:")
    try:
        db.executescript(b.code)
        assert db.execute("SELECT id,name FROM flags").fetchall() == [(1, None)]
        flags = db.execute("PRAGMA table_info(flags)").fetchall()
        users = db.execute("PRAGMA table_info(users)").fetchall()
        assert [r[1:3] for r in flags] == [("id", "INTEGER"), ("name", "VARCHAR(80)")]
        assert users[0][1:3] == ("id", "INTEGER") and users[0][5] == flags[0][5] == 1
    finally:
        db.close()
    return b.result(
        "ejecutado",
        f"SQLite {sqlite3.sqlite_version}: se ejecutó el SQL literal. PRAGMA confirmó las claves primarias, tipo VARCHAR(80) de flags.name y SELECT devolvió [(1, None)].",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core", type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "datos.tsv")
    args = parser.parse_args()
    from importlib.metadata import version

    assert version("Faker") == "40.54.0"
    src = Sources(check_origin(args.core.resolve()))
    counts = Counter()
    rows = []
    for b in seleccionar("datos"):
        counts[b.page] += 1
        try:
            if b.lang == "sql":
                row = sql(b)
            elif "/faker/reference/" in b.page:
                row = catalog(b, src.core)
            elif b.page.endswith(("/commands", "/drivers")):
                row = command(b, src)
            else:
                row = declared(b, counts[b.page], src)
        except Exception as e:
            why = f"{type(e).__name__}: {e}"[:3100]
            row = b.result(
                "bloqueado",
                f"Se intentó contrastar {b.heading} con el tag y su backend.",
                why,
            )
            if b.page.startswith("en/"):
                print(b.page, b.ordinal, repr(b.code[:65]), why[:1200], flush=True)
        rows.append(row)
    save(args.output.resolve(), rows)
    print(Counter(x["estado"] for x in rows))


if __name__ == "__main__":
    main()
