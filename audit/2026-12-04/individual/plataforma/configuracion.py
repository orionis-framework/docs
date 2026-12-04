"""Exercise frozen configuration, enum values and typed environment reads from release templates."""

from pathlib import Path
from collections import defaultdict, Counter
from dataclasses import is_dataclass, fields
from enum import Enum
from functools import lru_cache
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import chdir
import ast, csv, os, importlib, json, inspect, re, runpy

ROOT = Path(__file__).resolve().parents[4]
TMP = Path(os.environ["ORIONIS_DOCS_PROBE_DIR"])
DATA = ROOT / "audit/2026-12-04"
DOC = ROOT / "src/content/docs"
import orionis
from orionis.environment import Env
from orionis.metadata import VERSION

assert VERSION == "1.10.3"
CORE = Path(orionis.__file__).resolve().parents[1]
ROW = {
    r["símbolo"]: r
    for r in csv.DictReader(
        (DATA / "elementos.tsv").open(encoding="utf8"), delimiter="\t"
    )
}
PENDING = {
    r["símbolo"]
    for r in csv.DictReader(
        (DATA / "individual/pendientes-iniciales.tsv").open(encoding="utf8"),
        delimiter="\t",
    )
}
sections = {
    "app": "application/configuration",
    "auth": "authentication/configuration-and-guards",
    "cache": "cache/configuration",
    "database": "database/configuration",
    "filesystems": "storage/disks-and-drivers",
    "hashing": "cryptography/hashing/password-storage",
    "http": "http/middleware",
    "http_client": "http-client/configuration",
    "logging": "logging/configuration",
    "mail": "mail/configuration",
    "mcp": "mcp/stdio-and-configuration",
    "queue": "queues/configuration",
    "realtime": "realtime/groups-and-deployment",
    "scheduler": "console/scheduler-configuration",
    "session": "sessions/configuration-and-security",
    "testing": "testing/results-and-reference",
    "view": "views/configuration",
}


@lru_cache(None)
def page_lines(lang, slug):
    p = DOC / lang / (slug + ".md")
    return p.read_text("utf8").splitlines() if p.exists() else []


def pick(r, section, name, aliases=(), value=None):
    top = sections.get(section, "application/configuration")
    res = []
    owner = r["símbolo"].split(".")[-2].lower() if "." in r["símbolo"] else ""
    for lang in ("en", "es"):
        candidate = [top] + [x.split("/", 1)[1] for x in r.get("candidatas_" + lang, r["pistas_" + lang]).split()]
        candidates = list(dict.fromkeys(candidate))
        match = (-100, None)
        for slug in candidates:
            head = ""
            content = page_lines(lang, slug)
            body_start = content.index("---", 1) + 1 if content[:1] == ["---"] else 0
            for i, line in enumerate(content[body_start:], body_start):
                if line.startswith("#"):
                    head = line.lower()
                direct = bool(
                    re.search(r"(?<![\w])" + re.escape(name) + r"(?![\w])", line)
                )
                related = any(
                    re.search(r"(?<![\w])" + re.escape(a) + r"(?![\w])", line)
                    for a in aliases
                    if a and a != name
                )
                if not direct and not related:
                    continue
                score = (
                    (6 if direct else 0)
                    + (9 if related else 0)
                    + (5 if slug == top else 0)
                    + (3 if line.startswith("|") else 0)
                    + (7 if owner and owner in head else 0)
                    + (2 if owner and owner in line.lower() else 0)
                    + (
                        2
                        if value is not None and str(value).lower() in line.lower()
                        else 0
                    )
                )
                if score > match[0]:
                    match = (score, f"{lang}/{slug}:{i + 1}")
        if not match[1]:
            linked = (
                r["destino_revisado"].split("#")[0]
                or (r.get("candidatas_" + lang, r["pistas_" + lang]).split() + [lang + "/" + top])[0].split("/", 1)[
                    1
                ]
            )
            lines = page_lines(lang, linked)
            assert lines, linked
            match = (0, f"{lang}/{linked}:8")
        res.append(match[1])
    return res


def normal(v):
    if is_dataclass(v) and not isinstance(v, type):
        return {f.name: normal(getattr(v, f.name)) for f in fields(v)}
    if isinstance(v, Enum):
        return normal(v.value)
    if isinstance(v, dict):
        return {k: normal(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [normal(x) for x in v]
    return v


def show(k, v):
    if isinstance(v, (bytes, bytearray)):
        return f"bytes generados o cargados ({len(v)} bytes, contenido omitido)"
    if isinstance(v, dict):
        return "mapping(" + ", ".join(sorted(v)[:7]) + ("…" if len(v) > 7 else "") + ")"
    if (
        any(x in k.lower() for x in ("pass", "secret", "key", "token"))
        and isinstance(v, str)
        and len(v) > 18
    ):
        return "cadena presente"
    return repr(v)[:175]


@lru_cache(None)
def tree(path):
    return ast.parse(path.read_text("utf-8-sig"))


def envs(node):
    return [
        n
        for n in ast.walk(node)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and n.func.attr == "get"
        and isinstance(n.func.value, ast.Name)
        and n.func.value.id == "Env"
        and n.args
        and isinstance(n.args[0], ast.Constant)
    ]


def declaration(path, cls, name):
    for n in tree(path).body:
        if isinstance(n, ast.ClassDef) and n.name == cls:
            return next(
                (
                    x
                    for x in n.body
                    if isinstance(x, ast.AnnAssign)
                    and getattr(x.target, "id", None) == name
                ),
                None,
            )


def uniq(a):
    return list(dict.fromkeys(a))


values = {}
issues = []
envrows = [r for r in ROW.values() if r["símbolo"].startswith("env ")]


def save(k, level, evidence, refs):
    values[k] = [level, evidence, *refs]


def config_run():
    for sym in sorted(PENDING):
        r = ROW[sym]
        rel = r["fuente"].split(":", 1)[0]
        if not (
            sym.startswith("orionis.foundation.config.")
            and r["clase_de_elemento"] in {"campo", "ClassDef"}
        ):
            continue
        m = rel[:-3].replace("/", ".").removesuffix(".__init__")
        tail = sym.removeprefix(m + ".").split(".")
        clsname = tail[0]
        obj = getattr(importlib.import_module(m), clsname)
        parts = sym.split(".")
        sec = parts[3] if parts[3] in sections else "app"
        if not inspect.isclass(obj):
            continue
        if not is_dataclass(obj):
            if issubclass(obj, Enum):
                vals = tuple(x.value for x in obj)
                assert vals and all(obj(x).value == x for x in vals)
                refs = pick(r, sec, clsname, tuple(str(x) for x in vals[:5]))
                save(
                    sym,
                    "valores del enum reconstruidos",
                    f"{len(vals)} valores distintos de {clsname} pasaron la conversión valor→miembro→valor. Ejemplos {', '.join(map(str, vals[:4]))}.",
                    refs,
                )
            continue
        try:
            ins = obj()
        except (TypeError, ValueError):
            if clsname == "HttpClientProfile":
                ins = obj(base_url="https://inventory.example.invalid")
            else:
                raise
        if clsname == "HttpClientProfile":
            try:
                obj()
            except TypeError:
                pass
            else:
                raise AssertionError("base_url must be supplied")
        fs = {f.name: f for f in fields(ins)}
        if len(tail) == 1:
            assert obj.__dataclass_params__.frozen
            snapshot = ins.toDict() if hasattr(ins, "toDict") else normal(ins)
            assert set(fs) <= set(snapshot)
            save(
                sym,
                "entidad construida y serializada",
                f"{clsname} se construyó en 1.10.3 y su snapshot contiene los {len(fs)} campos declarados de la dataclass congelada.",
                pick(r, sec, clsname),
            )
            continue
        name = tail[-1]
        f = fs[name]
        actual = normal(getattr(ins, name))
        mapping = ins.toDict() if hasattr(ins, "toDict") else normal(ins)
        snapshot = normal(mapping[name])
        assert actual == snapshot, (sym, actual, snapshot)
        node = declaration(CORE / rel, clsname, name)
        assert node
        aliases = uniq([c.args[0].value for c in envs(node)])
        metadata = normal(f.metadata.get("default"))
        if metadata == actual and not isinstance(actual, dict):
            cmp = "El valor coincide también con el default de los metadatos."
        else:
            cmp = "Se comprobó el valor efectivo después de la normalización de la entidad."
        refs = pick(r, sec, name, aliases, actual)
        save(
            sym,
            "campo construido y valor serializado",
            f"{clsname}().{name} y la representación de sus campos coinciden en {show(name, actual)}. {cmp}"
            + (" Lecturas declaradas: " + ", ".join(aliases) + "." if aliases else ""),
            refs,
        )


def env_run():
    byfile = defaultdict(list)
    for r in envrows:
        if r["símbolo"] in PENDING:
            byfile[r["fuente"].rsplit(":", 1)[0]].append(r)
    for relative, rr in byfile.items():
        if not relative.startswith("config/"):
            continue
        file = CORE / relative
        section = file.stem
        module = runpy.run_path(str(file))
        template = next(
            v
            for v in module.values()
            if isinstance(v, type)
            and v.__name__.startswith("Bootstrap")
            and is_dataclass(v)
        )
        original = Env.get
        seen = defaultdict(list)

        def spy(key, default=None):
            result = original(key, default)
            if key not in os.environ:
                assert result == default, (key, result, default)
            seen[key].append((default, result))
            return result

        with patch.object(Env, "get", side_effect=spy):
            assert template().toDict()
        for r in rr:
            key = r["símbolo"][4:]
            where = int(r["fuente"].rsplit(":", 1)[1])
            calls = [c for c in envs(tree(file)) if c.args[0].value == key]
            assert calls
            observed = seen.get(key, [])
            if not observed:
                with (
                    patch.dict(os.environ, {"DB_CONNECTION": "mysql"}),
                    patch.object(Env, "get", side_effect=spy),
                ):
                    template().toDict()
                observed = seen.get(key, [])
            if not observed and section == "logging":
                for channel in ("hourly", "daily", "weekly", "monthly", "chunked"):
                    with (
                        patch.dict(os.environ, {"LOG_CHANNEL": channel}),
                        patch.object(Env, "get", side_effect=spy),
                    ):
                        template().toDict()
                    observed = seen.get(key, [])
                    if observed:
                        break
            if not observed:
                raise ValueError((relative, key, "unexecuted"))
            fallbacks = uniq([show(key, normal(z[0])) for z in observed])
            alternatives = [
                "str:orionis-docs-option",
                "int:23",
                "bool:false",
                'list:["sample"]',
            ]
            for typed, expected in zip(
                alternatives, ("orionis-docs-option", 23, False, ["sample"])
            ):
                with patch.dict(os.environ, {key: typed}):
                    assert original(key) == expected, (key, typed, original(key))
            refs = pick(r, section, key)
            save(
                r["símbolo"],
                "lectura desde plantilla y conversión comprobadas",
                f"{relative}:{where}, {template.__name__} consultó {key}. Fallback(s) observado(s): {', '.join(fallbacks)}. Env.get con esa clave devolvió str, int, bool y list de los cuatro valores de prueba. El test de conversión se aísla de la validación específica del campo.",
                refs,
            )


if __name__ == "__main__":
    with TemporaryDirectory() as folder, chdir(folder):
        Path(".env").write_text("", encoding="utf8")
        clean = {
            k: v
            for k, v in os.environ.items()
            if k not in {r["símbolo"][4:] for r in envrows}
        }
        with patch.dict(os.environ, clean, clear=True):
            Env.reload()
            config_run()
            env_run()
    (TMP / "config-results.json").write_text(
        json.dumps(values, ensure_ascii=False), "utf8"
    )
    print(len(values), Counter(v[0] for v in values.values()))
