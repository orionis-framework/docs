"""Cross-reference source declarations and documented entry points in one release."""
import argparse
import ast
from collections import defaultdict
from dataclasses import fields, is_dataclass
import csv
import hashlib
import importlib
import inspect
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from contextlib import chdir
from textwrap import dedent

from repetir import DOCS, EVIDENCE, RELEASE, check_origin, git

OUT = Path(__file__).resolve().parent
FENCES = re.compile(r"^ *```(?:python|py)(?:[ \t][^\n]*)?\n(.*?)^ *```[ \t]*$", re.M | re.S)
TOKENS = re.compile(r"--[\w-]+|[\w]+(?::[\w-]+)+|[A-Za-z_]\w*")
DECL = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)


def write(name, header, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def module_name(source, file):
    parts = list(file.relative_to(source).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def inventory(source):
    decisions = {}
    consumer_entries = set()
    for name in ("decisiones", "alternativas"):
        table = OUT / "ambiguas" / (name + ".tsv")
        if table.is_file():
            with table.open(encoding="utf-8") as stream:
                for decision in csv.DictReader(stream, delimiter="\t"):
                    key = decision["símbolo"]
                    if key in decisions:
                        raise ValueError(f"Decisión de superficie duplicada: {key}")
                    decisions[key] = decision
                    if name == "alternativas":
                        consumer_entries.add(key)
    catalog = json.loads((DOCS / "config/documentation-menu.json").read_bytes())["pages"]
    historical_blobs = {}
    for record in git(DOCS, "ls-tree", "-r", EVIDENCE, "src/content/docs", "src/pages").decode().splitlines():
        meta, filename = record.split("\t", 1)
        historical_blobs[filename] = meta.split()[-1]
    examples, page_words, imports, changes = {}, {}, defaultdict(set), {}
    snippets = []
    block_ranges = defaultdict(list)
    snippet_refs = defaultdict(set)
    platform_check = ast.parse(git(DOCS, "show", f"{EVIDENCE}:audit/1.10.3/platform_examples.py"))
    value_guides = next(ast.literal_eval(n.value) for n in platform_check.body if isinstance(n, ast.Assign)
                        and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "VALUE_GUIDES")
    for page in catalog:
        for lang, slug in page["slug"].items():
            rel = slug.lstrip("/")
            suffix, base = ("md", "src/content/docs") if page["kind"] == "doc" else ("astro", "src/pages")
            path = DOCS / base / (rel + "." + suffix)
            content = path.read_text("utf-8")
            raw = content.encode("utf-8")
            digest = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
            changes[rel] = ("idéntica a 7367c73" if digest == historical_blobs.get(path.relative_to(DOCS).as_posix())
                            else "revisar texto actual")
            page_words[rel] = set(TOKENS.findall(content))
            blocks = list(FENCES.finditer(content))
            provider_headings = list(re.finditer(r"^## `(\w+)`", content, re.M)) if "/faker/reference/" in rel else []
            examples[rel] = len(blocks)
            for number, block in enumerate(blocks, start=1):
                line = content.count("\n", 0, block.start(1)) + 1
                evidence = "estático / repetir.py static"
                try:
                    tree = ast.parse(dedent(block[1]))
                except (SyntaxError, IndentationError):
                    tree = ast.Module(body=[], type_ignores=[])
                if "/faker/reference/" in rel:
                    evidence = "fixture / faker" if number == 1 else "ejecutado / faker"
                elif rel.split("/")[1] in {"application", "console", "utilities", "environment"}:
                    stem = path.stem
                    walk = stem in {"abstract-classes", "concrete-classes", "instances", "modules", "scheduler-frequencies"}
                    if walk and not re.fullmatch(r"\s*(?:async )?def [^\n]+: \.\.\.\s*", block[1]):
                        evidence = "recorrido / platform"
                    elif (stem == "runtime-utilities" and "import DateTime" in block[1]) or (
                            stem in value_guides and any(isinstance(n, ast.Assert) for n in tree.body)
                            and any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in tree.body)):
                        evidence = "ejecutado / platform"
                elif path.stem in {"column-types", "schema-modifiers", "query-plans", "query-filters",
                                   "joins-and-subqueries"} and "/database/" in rel:
                    if any(isinstance(n, (ast.Assign, ast.Assert)) for n in tree.body):
                        evidence = "evaluado / data"
                elif rel.split("/", 1)[1] == "logging" and number <= 2:
                    evidence = "ruta y controlador / logging_example.py"
                elif rel.split("/")[1] == "testing":
                    evidence = "ejercitado en el proyecto Blank / testing/README.md"
                elif rel.endswith("/getting-started/quick-start"):
                    evidence = "ejecutado en el proyecto Blank / onboarding/README.md"
                elif rel.endswith("/validation/constraints-and-reference") and re.search(
                        r"^class \w+Controller\(BaseController\):", block[1], re.M):
                    evidence = "controlador y dos peticiones / repetir.py web"
                elif rel.split("/", 1)[1] == "http-client/requests":
                    evidence = "cargado en módulo de servicios / repetir.py web"
                if (rel.endswith("/utilities/extensions/runtime-utilities")
                        and "from orionis.support.formatter.serializer import Parser" in block[1]):
                    evidence = "ejecutado / ambiguas/comprobar_soporte.py"
                snippets.append((rel, line, hashlib.sha256(block[1].encode()).hexdigest(), evidence))
                block_ranges[rel].append((line, line + len(block[1].splitlines()) - 1))
                location = f"{rel}:{line}"
                if provider_headings:
                    preceding = [h[1] for h in provider_headings if h.start() < block.start()]
                    if preceding:
                        snippet_refs["Factory.fake." + preceding[-1]].add(location)
                if evidence == "controlador y dos peticiones / repetir.py web":
                    controller = re.search(r"^class (\w+)Controller\(BaseController\):", block[1], re.M)
                    snippet_refs["orionis.schemas.constraints." + controller[1]].add(location)
                bindings = {}
                for node in ast.walk(tree):
                    if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "orionis":
                        for obj in node.names:
                            imports[(node.module, obj.name)].add(rel)
                            symbol = node.module + "." + obj.name
                            bindings[obj.asname or obj.name] = symbol
                            snippet_refs[symbol].add(location)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in bindings:
                        snippet_refs[bindings[node.value.id] + "." + node.attr].add(location)
    declarations, entries, source_lines = {}, defaultdict(set), {}
    test_uses = set()
    for f in (source / "tests").rglob("*.py"):
        for n in ast.walk(ast.parse(f.read_text("utf-8-sig"))):
            if isinstance(n, ast.ImportFrom) and (n.module or "").startswith("orionis"):
                test_uses.update((n.module, a.name) for a in n.names)
    for f in sorted((source / "orionis").rglob("*.py")):
        module = module_name(source, f)
        tree = ast.parse(f.read_text("utf-8-sig"))
        for n in tree.body:
            if isinstance(n, DECL):
                key = (module, n.name)
                declarations[key] = n
                source_lines[key] = f"{f.relative_to(source).as_posix()}:{n.lineno}"
                if isinstance(n, ast.ClassDef) and (".contracts." in module
                        or module.startswith("orionis.foundation.config.") and ".entities." in module):
                    entries[key].add("declaración")
                if key == ("orionis.localization.validators", "validate_locale"):
                    entries[key].add("referencia explícita en ambas guías de locales")
            elif isinstance(n, ast.TypeAlias) and not n.name.id.startswith("_"):
                key = module, n.name.id
                declarations[key] = n
                source_lines[key] = f"{f.relative_to(source).as_posix()}:{n.lineno}"
                entries[key].add("declaración de alias PEP 695")
            elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
                source_lines[module, n.target.id] = f"{f.relative_to(source).as_posix()}:{n.lineno}"
        if any(isinstance(target, ast.Name) and target.id == "__all__" for n in tree.body
               for target in getattr(n, "targets", [getattr(n, "target", None)])):
            package = importlib.import_module(module)
            for name in getattr(package, "__all__", ()):
                entries[(module, name)].add("export")
    for entry in imports:
        entries[entry].add("example")
    for key in consumer_entries:
        module = decisions[key]["declaración"].partition(":")[0].removesuffix(".py").replace("/", ".")
        owner = key.removeprefix(module + ".").split(".")[0]
        entries[(module, owner)].add("entrada de consumo comprobada al delimitar el protocolo")
    # Reexports of classes/functions resolve to one definition. Scalar constants
    # stay attached to the defining name rather than matching by value.
    aliases, kinds = defaultdict(set), defaultdict(set)
    runtime_classes = {}
    uses, supported = defaultdict(set), set()
    for (module, name), evidence in sorted(entries.items()):
        if name == "*":
            continue
        key = (module, name)
        try:
            package = importlib.import_module(module)
            target = vars(package).get("_EXPORTS", {}).get(name)
            if isinstance(target, tuple) and len(target) == 2:
                key = target
            obj = getattr(package, name)
        except (ImportError, AttributeError):
            obj = None
        if obj is not None and (inspect.isclass(obj) or inspect.isfunction(obj)) and (
                getattr(obj, "__module__", "") or "").startswith("orionis"):
            key = (obj.__module__, obj.__name__)
            if inspect.isclass(obj):
                runtime_classes[key] = obj
        elif key not in declarations:
            spec = importlib.util.find_spec(module)
            if spec and spec.origin and Path(spec.origin).is_file():
                file = Path(spec.origin)
                body = ast.parse(file.read_text("utf-8-sig"))
                for n in body.body:
                    if isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("orionis"):
                        for a in n.names:
                            if (a.asname or a.name) == name:
                                key = n.module, a.name
                defining_file = source / (key[0].replace(".", "/") + ".py")
                source_lines.setdefault(key, (defining_file if defining_file.is_file() else file).relative_to(source).as_posix())
        aliases[key].add(module + "." + name)
        kinds[key].update(evidence)
        uses[key].update(imports[module, name])
        if (module, name) in test_uses:
            supported.add(key)
    rows, reverse, relations = {}, defaultdict(set), set()

    def add(symbol, where, kind, surface, proof, refs=(), spellings=()):
        paths = sorted(set(refs))
        rows[symbol] = (where, kind, surface, proof, " ".join(sorted(spellings)),
                        " ".join(p for p in paths if p.startswith("en/")),
                        " ".join(p for p in paths if p.startswith("es/")))
        for p in paths:
            reverse[p].add(symbol)

    for key in sorted(aliases):
        module, name = key
        canonical = module + "." + name
        if not canonical.startswith("orionis."):
            continue
        node = declarations.get(key)
        refs = set(uses[key])
        if len(name) > 2 and name[0].isupper():
            refs.update(p for p, words in page_words.items() if name in words)
        surface = "D"
        if ".contracts." in module and (uses[key] or
                ("export" in kinds[key] and (key in supported or refs))):
            surface = "B"
        elif module.startswith("orionis.support.facades.") or (uses[key] and key in supported):
            surface = "A"
        elif name.startswith(("_global_", "_filter_")) and module.startswith("orionis.view."):
            surface = "C"
        proof = " + ".join(sorted(kinds[key]))
        if surface == "C":
            proof += "; fábrica Python para registro Jinja"
        if key in supported:
            proof += " + import de prueba"
        where = source_lines.get(key, module.replace(".", "/") + ".py")
        add(canonical, where, type(node).__name__ if node else "entrada",
            surface, proof, refs, aliases[key] - {canonical})
        if module == "orionis.schemas.fields":
            file = source / "orionis/schemas/fields.py"
            for n in ast.parse(file.read_text("utf-8")).body:
                if isinstance(n, ast.ImportFrom) and n.module == "typing":
                    for a in n.names:
                        if a.asname == name:
                            relations.add((canonical, "alias de", "typing." + a.name))
                            rows[canonical] = (f"orionis/schemas/fields.py:{n.lineno}", *rows[canonical][1:])
        if not isinstance(node, ast.ClassDef):
            continue
        cls = runtime_classes.get(key)
        if cls is not None:
            for base in inspect.getmro(cls)[1:]:
                if base.__module__.startswith("orionis."):
                    relations.add((canonical, "hereda", base.__module__ + "." + base.__name__))
        facade = module.startswith("orionis.support.facades.")
        if facade and cls is not None and "getFacadeAccessor" in vars(cls):
            target = cls.getFacadeAccessor()
            accessor = target if isinstance(target, str) else target.__module__ + "." + target.__name__
            relations.add((canonical, "delega en", accessor))
        members = [n for n in node.body if isinstance(n, DECL + (ast.AnnAssign,))]
        if facade:
            stub = source / (module.replace(".", "/") + ".pyi")
            if stub.is_file():
                for cls in ast.parse(stub.read_text("utf-8")).body:
                    if isinstance(cls, ast.ClassDef) and cls.name == name:
                        members.extend(n for n in cls.body if isinstance(n, DECL))
        common_file = where.split(":")[0]
        implemented = {n.name for n in members if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                       and not any(ast.unparse(d).split(".")[-1] == "overload" for d in n.decorator_list)}
        for n in members:
            field = isinstance(n, ast.AnnAssign)
            attr = getattr(n.target, "id", "") if field else n.name
            if not attr or attr.startswith("_"):
                continue
            if not field and attr in implemented and any(ast.unparse(d).split(".")[-1] == "overload"
                                                        for d in n.decorator_list):
                continue
            symbol = canonical + "." + attr
            if symbol in rows:
                continue
            file = common_file
            if n not in node.body:
                file = file.removesuffix(".py") + ".pyi"
            refs_here = {p for p in refs if attr in page_words[p]}
            if facade and attr in {"resolve", "pin", "getFacadeAccessor"}:
                refs_here.update(p for p, words in page_words.items()
                                 if p.endswith("/application/container/facades") and attr in words)
            # An identifier and its owner on a page locate evidence for review.
            # Dynamic receiver identity and prose are not inferred from this match.
            prop = not field and any(ast.unparse(dec) == "property" for dec in getattr(n, "decorator_list", ()))
            kind = "campo" if field else "propiedad" if prop else type(n).__name__
            classification = "A" if facade and n not in node.body else "B" if surface == "B" else "D"
            add(symbol, f"{file}:{n.lineno}", kind, classification,
                "miembro declarado; cruce por propietario y nombre", refs_here)

    from orionis.console.core.commands import CORE_COMMANDS
    for cmd in CORE_COMMANDS:
        signature = cmd.signature
        abi = Path(inspect.getfile(cmd)).relative_to(source).as_posix()
        refs = {p for p, words in page_words.items() if signature in words and "/console" in p}
        add("reactor " + signature, abi, "CLI", "A", "CORE_COMMANDS + signature", refs)
        for arg in cmd.arguments or ():
            flags = arg.name_or_flags
            flags = (flags,) if isinstance(flags, str) else flags
            key = "reactor " + signature + " " + " ".join(flags)
            add(key, abi, "argumento", "A", "Argument activo, incluidos los heredados",
                {p for p in refs if set(flags) & page_words[p]})
    for f in sorted((source / "config").glob("*.py")):
        for n in ast.walk(ast.parse(f.read_text("utf-8-sig"))):
            if isinstance(n, ast.ImportFrom) and (n.module or "").startswith("orionis.foundation.config."):
                for alias in n.names:
                    model = getattr(importlib.import_module(n.module), alias.name, None)
                    if not (inspect.isclass(model) and is_dataclass(model)):
                        continue
                    type_name = model.__module__ + "." + model.__name__
                    for key in [type_name, *(type_name + "." + k.name for k in fields(model) if k.init)]:
                        if key in rows:
                            where, kind, _, _, synonyms, en, es = rows[key]
                            rows[key] = (where, kind, "A", f"Plantilla config/{f.name}:{n.lineno} + dataclass",
                                         synonyms, en, es)
            if not isinstance(n, ast.Call) or not n.args or not isinstance(n.args[0], ast.Constant):
                continue
            if ast.unparse(n.func) not in ("Env.get", "env"):
                continue
            name = n.args[0].value
            if not isinstance(name, str):
                continue
            add("env " + name, f"config/{f.name}:{n.lineno}", "entorno", "A",
                "lectura en plantilla oficial", {p for p, words in page_words.items() if name in words})
    env_core = "orionis/environment/core/dot_env.py"
    for n in ast.walk(ast.parse((source / env_core).read_text("utf-8"))):
        if isinstance(n, ast.Constant) and n.value == "PYTHON_DOTENV_DISABLED":
            add("env " + n.value, f"{env_core}:{n.lineno}", "entorno", "A", "DotEnv.__loadValues",
                {p for p, words in page_words.items() if n.value in words})
    provider = "orionis/view/provider.py"
    for n in ast.walk(ast.parse((source / provider).read_text("utf-8"))):
        if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.target.id in {"_globals", "_filters"}:
            for k, v in zip(n.value.keys, n.value.values):
                name = k.value
                add("Jinja " + name, f"{provider}:{k.lineno}", n.target.id.strip("_"), "A",
                    ast.unparse(v.func) + " registrado en ViewProvider",
                    {p for p, words in page_words.items() if "/views" in p and name in words})
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Subscript):
            target = n.targets[0]
            if ast.unparse(target.value) == "_globals" and isinstance(target.slice, ast.Constant):
                name = target.slice.value
                add("Jinja " + name, f"{provider}:{n.lineno}", "global", "A",
                    "alias registrado por ViewProvider",
                    {p for p, words in page_words.items() if "/views" in p and name in words})
    fake_stub = "orionis/orm/factories/fake.pyi"
    fake_class = next(n for n in ast.parse((source / fake_stub).read_text()).body
                      if isinstance(n, ast.ClassDef) and n.name == "_ProviderMethods")
    provider_lines = {n.name: n.lineno for n in fake_class.body if isinstance(n, ast.FunctionDef)}
    provider_pages = defaultdict(set)
    for p in examples:
        if "/faker/reference/" in p:
            content = (DOCS / "src/content/docs" / (p + ".md")).read_text("utf-8")
            for name in re.findall(r"^## `(\w+)`", content, re.M):
                provider_pages[name].add(p)
    for name in sorted(provider_lines.keys() | provider_pages.keys()):
        typed = name in provider_lines
        where = f"{fake_stub}:{provider_lines[name]}" if typed else "orionis/orm/factories/fake.py:182"
        add("Factory.fake." + name, where, "proveedor Faker", "A",
            "stub + despacho por proveedor" if typed else "despacho dinámico con ámbito de locale",
            provider_pages[name])
    reviewed = {}
    for overlay in sorted(OUT.glob("*/superficie.tsv")):
        with overlay.open(encoding="utf-8-sig") as handle:
            for decision in csv.DictReader(handle, delimiter="\t"):
                key = decision["símbolo"]
                if key not in rows:
                    raise ValueError(f"Unknown classification {key} in {overlay}")
                if key in reviewed:
                    raise ValueError(f"Repeated classification {key} in {overlay}")
                reviewed[key] = (decision["página"], overlay.relative_to(OUT).as_posix())
                where, kind, _, _, synonyms, en, es = rows[key]
                common = decision["página"].split("#", 1)[0].strip("/")
                for lang in ("en", "es"):
                    if f"{lang}/{common}" in examples:
                        reverse[f"{lang}/{common}"].add(key)
                        if lang == "en":
                            en = " ".join(sorted(set(en.split()) | {"en/" + common}))
                        else:
                            es = " ".join(sorted(set(es.split()) | {"es/" + common}))
                rows[key] = (where, kind, decision["superficie"], decision["justificación"], synonyms, en, es)
    write("relaciones.tsv", ("entrada", "relación", "destino"), sorted(relations))
    from orionis.schemas import constraints
    rules = {f"{rule.__module__}.{rule.__name__}" for name in constraints.__all__
             for rule in (getattr(constraints, name),)}
    signatures = {}
    signature_file = OUT / "firmas.tsv"
    if signature_file.is_file():
        with signature_file.open(encoding="utf-8") as stream:
            signatures = {r["símbolo"]: r for r in csv.DictReader(stream, delimiter="\t")}

    individual = {}
    ledger = OUT / "individual/verificaciones.tsv"
    if ledger.is_file():
        with ledger.open(encoding="utf-8") as stream:
            for record in csv.DictReader(stream, delimiter="\t"):
                key = record["símbolo"]
                value = rows[key]
                if key in individual or value[0] != record["fuente"] or value[2] != record["superficie"]:
                    raise ValueError(f"El expediente individual no corresponde a la fuente o clasificación de {key}")
                individual[key] = record
                for locale in ("en", "es"):
                    route = record[locale].split(":")[0]
                    if route not in examples:
                        raise ValueError(f"No existe el destino {route} de {key}")
                    reverse[route].add(key)

    for key, result in decisions.items():
        entry = rows[key]
        if (entry[0], entry[2]) != (result["declaración"], result["superficie"]):
            raise ValueError(f"El inventario y la revisión de superficie discrepan para {key}")
    executed_blocks = defaultdict(set)
    for route, line, _, selector in snippets:
        if selector == "ejecutado / ambiguas/comprobar_soporte.py":
            executed_blocks[route, line].update(consumer_entries)
    if individual:
        proven_levels = {"valores": "aserción de ejemplo ejecutada EN/ES",
                         "plataforma": "aserciones de la guía ejecutadas en EN/ES",
                         "datos": "ejemplo de columna ejecutado EN/ES"}
        for batch, level in proven_levels.items():
            with (OUT / "individual" / (batch + ".tsv")).open(encoding="utf-8") as stream:
                for record in csv.DictReader(stream, delimiter="\t"):
                    if record["nivel"] != level:
                        continue
                    for locale in ("en", "es"):
                        route, source_line = record[locale].rsplit(":", 1)
                        start = next(lo for lo, hi in block_ranges[route] if lo <= int(source_line) <= hi)
                        executed_blocks[route, start].add(record["símbolo"])
    replay = {}
    for cohort in ("ejecucion", "previos"):
        replay_table = OUT / cohort / "verificaciones.tsv"
        if not replay_table.exists():
            continue
        with replay_table.open(encoding="utf-8", newline="") as stream:
            for item in csv.DictReader(stream, delimiter="\t"):
                key = item["página"], int(item["ordinal"])
                if key in replay:
                    raise ValueError(f"Observación duplicada entre cohortes para {key}")
                replay[key] = dict(item, cohorte=cohort)
    ordinals = defaultdict(int)
    example_rows = []
    matched = set()
    for route, line, digest, previous_selector in snippets:
        ordinals[route] += 1
        key = route, ordinals[route]
        item = replay.get(key, {})
        if item:
            if item["sha256_actual"] != digest or int(item["línea_actual"]) != line:
                raise ValueError(f"Verificación de ejemplo caducada para {key}")
            matched.add(key)
        source = item["cohorte"] + "/" + item["expediente"] if item else ""
        selector = (item["estado"] + " / " + source) if item else previous_selector
        example_rows.append((route, line, digest, selector, " ".join(sorted(executed_blocks[route, line])),
                             key[1], item.get("estado",""), item.get("evidencia",""), item.get("condición",""),
                             source, item.get("selector_previo", previous_selector), item.get("cohorte","")))
    if matched != replay.keys():
        raise ValueError("El inventario contiene verificaciones sin bloque de documentación")
    if (OUT / "previos/verificaciones.tsv").is_file() and len(matched) != len(snippets):
        raise ValueError("Faltan observaciones individuales para bloques de las guías actuales")
    write("ejemplos.tsv", ("página", "línea", "sha256_bloque", "selector_de_evidencia",
          "símbolos_ejercitados_en_el_bloque", "ordinal", "estado_de_esta_revisión", "evidencia",
          "condición", "expediente", "selector_anterior", "cohorte"), example_rows)

    def verification(key, row):
        if key in decisions:
            record = decisions[key]
            level = ("uso de aplicación ejercitado" if key in consumer_entries
                     else "clasificación contrastada con consumidores y pruebas del tag")
            return level, f"{record['observación']} | {record['prueba_del_tag']}"
        if key in individual:
            item = individual[key]
            return item["nivel"], "individual/" + item["origen"] + " | " + item["evidencia"]
        if key in rules:
            return "aceptación y rechazo por HTTP", "repetir.py web en/es, 49 restricciones"
        if key.startswith("orionis.metadata.framework."):
            return "export, tipo y valor ejecutados", "configuracion.py"
        if key.startswith("orionis.foundation.config.startup.Configuration.") and row[1] == "campo":
            return "tipo del valor predeterminado ejecutado", "configuracion.py"
        if key.startswith(("orionis.foundation.directory.Directory.", "orionis.foundation.contracts.directory.IDirectory.")):
            return "accesor concreto, clave y ruta cotejados", "configuracion.py"
        if key.endswith(("HTTPProxies.trusted_proxies", "Argument.extra", "BaseExceptionHandler.report", "FailureContext.correlation_id")
                        ) or ".listener.IBaseTaskListener." in key:
            return "comportamiento comprobado en Blank", "platform/README.md"
        if key.startswith("orionis.http.adapters.request.contracts.transport.TransportAdapter."):
            return "implementaciones ASGI y RSGI ejercitadas", "build/README.md"
        if key.startswith("orionis.http.client.contracts.transport.IHttpTransport."):
            return "contrato de transporte con fake local", "build/README.md"
        if key in {"orionis.schemas.compiler.MetaCompiler.compile", "orionis.schemas.compiler.MetadataConflictError",
                   "orionis.schemas.fields.AnyOf", "orionis.database.migrations.events.NO_EVENTS",
                   "orionis.session.contracts.session.ISession.started", "orionis.session.session.Session.started",
                   "orionis.http.default.contracts.responses.IDefaultResponses.health"}:
            return "comportamiento o identidad comprobados", "resultados.md / exportaciones/superficie.tsv"
        if reviewed.get(key, ("", ""))[1] == "reflexion/superficie.tsv":
            return "contrato comparado con implementación", "reflexion/superficie.tsv"
        if key.startswith("Factory.fake."):
            return "bloque del proveedor evaluado", "repetir.py faker"
        if key.startswith("env HTTP_CLIENT_") or ".HttpClientConfig." in key and row[1] == "campo":
            return "default y correspondencia comprobados", "configuracion.py + tests/http/client/test_bootstrap.py"
        if key in {"env PYTHON_DOTENV_DISABLED", "orionis.environment.facade.Env.get",
                   "orionis.environment.facade.Env.all", "orionis.environment.facade.Env.reload"}:
            return "precedencia ejecutada", "configuracion.py"
        if key == "orionis.support.facades.logger.Log.info" or key == "orionis.logging.logger.Logger.info":
            return "escritura y lectura de archivo", "logging_example.py"
        if key.startswith("reactor ") and row[1] == "CLI":
            return "nombre en registro y referencia CLI", "repetir.py platform"
        if key.startswith("reactor ") and row[1] == "argumento" and "--" in key and row[5] and row[6]:
            return "opción en Argument y mención bilingüe", "inventario.py / CORE_COMMANDS"
        if ".datetime.DateTime." in key and row[1] == "FunctionDef":
            return "parámetros y defaults contrastados", "repetir.py platform"
        if row[2] == "C":
            return "excluido de la referencia de uso directo", row[3]
        if key in signatures and signatures[key]["en"] and signatures[key]["es"]:
            return "parámetros y defaults de la firma publicados en EN/ES", "firmas.tsv"
        return "pendiente de comprobación individual", "consultar matriz del módulo"
    trace_file = OUT / "llamadas.tsv"
    traces = {}
    if trace_file.exists():
        with trace_file.open(encoding="utf-8-sig") as stream:
            traces = {r["símbolo"]: r["pruebas"] for r in csv.DictReader(stream, delimiter="\t")}
    for key, names in aliases.items():
        canonical = ".".join(key)
        for alias in names - {canonical}:
            for spelling in [k for k in snippet_refs if k == alias or k.startswith(alias + ".")]:
                snippet_refs[canonical + spelling[len(alias):]].update(snippet_refs[spelling])
    def coverage_details(key, value):
        level, proof = verification(key, value)
        if value[2] == "C":
            status = "excluido con justificación"
        elif value[2] == "D":
            status = "pendiente de determinar compatibilidad"
        elif level.startswith("pendiente"):
            status = "pendiente de validación individual"
        else:
            status = "comprobado al nivel indicado"
        item = decisions.get(key, individual.get(key, {}))
        return (level, proof, *reviewed.get(key, ("", "")), traces.get(key, ""),
                " ".join(sorted(snippet_refs.get(key, ()))), status, RELEASE,
                item.get("en", ""), item.get("es", ""), item.get("otras_comprobaciones", ""),
                ("entrada de consumo incorporada" if key in consumer_entries else "D") if key in decisions else "",
                item.get("uso_en_core", ""), item.get("prueba_del_tag", ""))

    def inventory_row(key, value):
        checked = decisions.get(key, individual.get(key, {}))
        candidates = value[5:7]
        pages = []
        for locale, clues in zip(("en", "es"), candidates, strict=True):
            references = set(clues.split())
            if checked:
                route = checked[locale].partition(":")[0]
                references.add(route)
                reverse[route].add(key)
            pages.append(" ".join(sorted(references)))
        return (key, *value[:5], *pages, *coverage_details(key, value), *candidates)

    write("elementos.tsv", ("símbolo", "fuente", "clase_de_elemento", "superficie", "evidencia_de_entrada",
                            "otros_imports", "pistas_en", "pistas_es", "nivel_individual", "comprobación",
                            "destino_revisado", "clasificación_revisada_en", "entrada_observada_en",
                            "bloques_asociados_por_import_o_uso", "estado", "commit",
                            "referencia_individual_en", "referencia_individual_es", "otras_comprobaciones_individuales",
                            "superficie_en_el_corte_anterior", "consumidor_en_1.10.3", "prueba_de_la_clasificación",
                            "candidatas_en", "candidatas_es"),
          (inventory_row(k, v) for k, v in sorted(rows.items())))
    changed_files = set(git(DOCS, "diff", "--name-only", "c62e21134591aa186b99f117be779f0049476e7d",
                            "--", "src/content/docs", "src/pages").decode().splitlines())
    def source_path(page, route):
        return ("src/content/docs" + route + ".md" if page["kind"] == "doc" else "src/pages" + route + ".astro")
    write("paginas.tsv", ("página", "tipo", "ruta", "bloques_python", "texto_vs_auditoría_previa",
                          "símbolos_asociados", "archivo", "acción_desde_base"),
          ((p["id"], p["kind"], route, examples[route.lstrip("/")], changes[route.lstrip("/")],
            " ".join(sorted(reverse[route.lstrip("/")])), source_path(p, route),
            "corregida" if source_path(p, route) in changed_files else "conservada")
           for p in catalog for route in p["slug"].values()))
    print(f"{RELEASE}: {len(rows)} entries, {len(examples)} page variants, {sum(examples.values())} Python fences")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_repo", type=Path)
    args = parser.parse_args()
    src = check_origin(args.core_repo.resolve())
    with TemporaryDirectory() as tmp, chdir(tmp):
        inventory(src)

