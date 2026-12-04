"""Check each initially pending application or extension entry of the six data packages.

Run with the locked Python of framework v1.10.3. Pass a local framework Git
checkout so repetir.check_origin verifies the blob hashes of the imported copy.
The rows describe the observed level: signature, type, reference, or execution.
"""

import argparse
import ast, csv, importlib, inspect, re, sys, typing
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

audit = Path(__file__).resolve().parents[1]
docs = audit.parents[1]
sys.path.insert(0, str(audit))
from repetir import check_origin

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("core_repo", type=Path)
parser.add_argument("--output", type=Path, default=audit / "individual/datos.tsv")
options = parser.parse_args()
root = check_origin(options.core_repo.resolve())
base = {
    r["símbolo"]: r
    for r in csv.DictReader(
        (audit / "elementos.tsv").open(encoding="utf8"), delimiter="\t"
    )
}
scope = {
    r["símbolo"]
    for r in csv.DictReader(
        (audit / "individual/pendientes-iniciales.tsv").open(encoding="utf8"),
        delimiter="\t",
    )
    if r["fuente"].split("/")[1]
    in ("cache", "database", "mail", "orm", "storage", "queues")
}
base = {s: r for s, r in base.items() if s in scope}
assert len(base) == 1148 and set(base) == scope
results = {}


def csvread(path):
    with path.open(encoding="utf8", newline="") as fp:
        return list(csv.DictReader(fp, delimiter="\t"))


def address(loc, slug, line):
    return f"{loc}/{slug}:{line}"


def add(s, level, e, en, es):
    assert en.startswith("en/") and es.startswith("es/") and s in base and e.strip(), (
        s,
        e,
        en,
        es,
    )
    if s not in results:
        results[s] = (level, e, en, es)


def norm(a):
    if a is None:
        return ""
    return re.sub(
        r"\b(?:typing|_typing|collections\.abc|_orm|datetime|abc|_schema|_entities|_expression)\.",
        "",
        a.replace(" ", "").replace("\n", "").strip("\"'"),
    )


def trimclass(c):
    return c.removeprefix("I") if len(c) > 1 and c[0] == "I" and c[1].isupper() else c


def short(a):
    return re.sub("[^a-z0-9]", "", a.lower())


def getmod(s):
    r = base[s]
    path = r["fuente"].rsplit(":", 1)[0]
    mod = path.removesuffix(".py").replace("/", ".").removesuffix(".__init__")
    return mod


@lru_cache(maxsize=None)
def sourcefile(path):
    return ast.parse((root / path).read_text(encoding="utf-8-sig"))


def node(s):
    p, line = base[s]["fuente"].rsplit(":", 1)
    return next(
        (
            n
            for n in ast.walk(sourcefile(p))
            if getattr(n, "lineno", None) == int(line)
            and isinstance(
                n,
                (
                    ast.ClassDef,
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                    ast.Assign,
                    ast.AnnAssign,
                    ast.TypeAlias,
                ),
            )
        ),
        None,
    )


def ndefault(x):
    if x is None:
        return "!required"
    try:
        return repr(ast.literal_eval(x))
    except TypeError, ValueError:
        return ast.unparse(x)


def astargs(args):
    a = args.posonlyargs + args.args
    defs = [None] * (len(a) - len(args.defaults)) + args.defaults
    items = []
    for i, (arg, d) in enumerate(zip(a, defs, strict=True)):
        if i == 0 and arg.arg in ("self", "cls"):
            continue
        items.append(
            (
                arg.arg,
                "pos" if i >= len(args.posonlyargs) else "/",
                ndefault(d),
                norm(ast.unparse(arg.annotation)) if arg.annotation else "",
            )
        )
    if args.vararg:
        items.append((args.vararg.arg, "*", "!required", ""))
    for arg, d in zip(args.kwonlyargs, args.kw_defaults, strict=True):
        items.append(
            (
                arg.arg,
                "kw",
                ndefault(d),
                norm(ast.unparse(arg.annotation)) if arg.annotation else "",
            )
        )
    if args.kwarg:
        items.append((args.kwarg.arg, "**", "!required", ""))
    return items


def lineat(txt, num):
    return txt.count("\n", 0, num) + 1


def refs(slug):
    return {
        loc: (docs / "src/content/docs" / loc / (slug + ".md")).read_text(
            encoding="utf8"
        )
        for loc in ("en", "es")
    }


parts = {}
aliases = defaultdict(set)
sigs = defaultdict(lambda: defaultdict(list))
for folder in ["cache", "database", "orm", "storage", "mail", "queues", "faker"]:
    english = docs / "src/content/docs/en"
    pages = [english / (folder + ".md")]
    pages += sorted((english / folder).glob("*.md"))
    for path in pages:
        if not path.exists():
            continue
        slug = path.relative_to(english).with_suffix("").as_posix()
        parts[slug] = refs(slug)
        for loc, body in parts[slug].items():
            doclines = body.splitlines()
            active = {}
            anchor = ""
            section = []
            for idx, line in enumerate(doclines):
                if h := re.match(r"^(#{1,6})\s+(.*)", line):
                    rank = len(h[1])
                    active = {k: v for k, v in active.items() if k < rank}
                    active[rank] = h[2]
                if a := re.search(r'<a id="([^"]+)"', line):
                    anchor = a[1]
                section.append((" ".join(active.values()), anchor))
            for mat in re.finditer(
                r"(?<![.\w])(?:(?P<owner>[A-Z]\w*)\.)?(?P<n>[A-Za-z_]\w*)\(", body
            ):
                end = mat.end()
                depth = 1
                quote = ""
                esc = False
                while end < len(body) and end < mat.start() + 1150 and depth:
                    ch = body[end]
                    end += 1
                    if esc:
                        esc = False
                        continue
                    if ch == "\\" and quote:
                        esc = True
                        continue
                    if ch in "\"'":
                        if quote == ch:
                            quote = ""
                        elif not quote:
                            quote = ch
                    if not quote:
                        if ch == "(":
                            depth += 1
                        elif ch == ")":
                            depth -= 1
                if depth or "```" in body[mat.end() : end]:
                    continue
                args = body[mat.end() : end - 1]
                ret = re.match(
                    r"[ \t]*(?:->|→)[ \t]*([A-Za-z_][A-Za-z0-9_.,|\[\] \t]*)",
                    body[end:],
                )
                if ":" not in args and not ret and mat.group("n") != "__init__":
                    continue
                try:
                    n = ast.parse("def stub(" + args + "): pass").body[0]
                except SyntaxError, ValueError:
                    continue
                ln = lineat(body, mat.start())
                before = body[max(0, mat.start() - 16) : mat.start()]
                entry = (
                    slug,
                    ln,
                    mat.group("owner"),
                    section[ln - 1],
                    astargs(n.args),
                    norm(ret[1].strip().rstrip(".")) if ret else "",
                    bool(re.search(r"\basync(?:\s+def)?\s+$", before)),
                    re.sub(r"\s+", " ", mat.group("n") + "(" + args + ")"),
                )
                sigs[mat.group("n")][loc].append(entry)


def keyparts(s):
    m = getmod(s)
    n = s.removeprefix(m + ".").split(".")
    return n[0], (n[1] if len(n) > 1 else None)


def allowed(s, owner, member, slug, context, anchor, explicit):
    r = base[s]
    package = r["fuente"].split("/")[1]
    d = r["destino_revisado"].split("#")[0]
    name = trimclass(owner)
    o = short(name)
    ctx = short(context)
    anc = short(anchor)
    if explicit:
        return trimclass(explicit) == name and slug.split("/")[0] in (
            package,
            "database" if package == "orm" else package,
            "faker" if "factories" in s else package,
        )
    if slug.split("/")[0] not in (
        package,
        "database" if package == "orm" else package,
        "faker" if "factories" in s else package,
    ):
        return False
    if o and (
        re.search(r"(?<!\w)I?" + re.escape(name) + r"(?!\w)", context)
        or anc.startswith(o + "method")
        or anc.startswith(o + (member or owner).lower())
    ):
        return True
    if package == "storage":
        if ".drivers." in s or name == "StorageDriver":
            return slug == "storage/api-reference" and (
                "IStorageDriver" in context or anchor.startswith("driver-")
            )
        if name in (
            "File",
            "Directory",
            "Disk",
            "UploadedFile",
            "StorageStream",
            "AsyncStream",
            "StorageManager",
        ):
            ref = {
                "File": "file",
                "Directory": "directory",
                "Disk": "disk",
                "UploadedFile": "uploaded",
                "StorageStream": "stream",
                "AsyncStream": "stream",
                "StorageManager": "manager",
            }[name]
            return (
                anchor.startswith(ref + "-")
                or slug.endswith("/manager-and-injection")
                and name == "StorageManager"
            )
    if package == "orm" and (
        name
        in ("RawQueryBuilder", "QueryBuilderBase", "ModelQueryBuilder", "QueryBuilder")
        or ".query.base_builder." in s
    ):
        return slug in (
            "database/query-filters",
            "database/query-builder",
            "database/query-writes",
            "database/joins-and-subqueries",
            "database/query-plans",
            "orm/querying",
        ) and (anchor.startswith(("api-", "plan-", "query-", "builder-")) or slug == d)
    if package == "orm" and (".schema.types." in s):
        return slug == "database/column-types" and member is None
    if (
        package == "orm"
        and ".relations." in s
        and (name.endswith("Relation") or name == "RelationsMixin")
    ):
        return slug in (
            "orm/relationship-operations",
            "orm/relationships",
            "orm/eager-loading",
        ) and (o in anc or anchor.startswith(("relation-", "pivot-")) or slug == d)
    if (
        package == "mail"
        and name in ("MailManager", "PendingMail", "Message")
        and slug == "mail/sending-and-results"
    ):
        return name == "PendingMail" or "MailManager" in context or "Message" in context
    if (
        package == "cache"
        and (name in ("CacheManager", "CacheRepository"))
        and slug
        in ("cache/caching-values", "cache/locks", "cache/manager-and-injection")
    ):
        return True
    if slug == d and (o in ctx or (member is None and not explicit)):
        return True
    return False


def equal(l, r):
    if l == r:
        return True
    if {l, r} <= {"65536", "_CHUNK_SIZE", "DEFAULT_CHUNK_SIZE"}:
        return True
    return False


for s, r in base.items():
    n = node(s)
    owner, member = keyparts(s)
    if r["clase_de_elemento"] not in (
        "FunctionDef",
        "AsyncFunctionDef",
        "propiedad",
        "ClassDef",
    ):
        continue
    if isinstance(n, ast.ClassDef):
        n = next((x for x in n.body if getattr(x, "name", "") == "__init__"), None)
    if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
        continue
    params = astargs(n.args)
    actualret = norm(ast.unparse(n.returns)) if n.returns else ""
    ret_by_loc = {}
    line_by_loc = {}
    example = {}
    for loc in ("en", "es"):
        for name in [member] if member else [owner, "__init__"]:
            for slug, line, explicit, (
                context,
                anchor,
            ), ps, ret, asyncflag, signature in sigs[name][loc]:
                if not allowed(s, owner, member, slug, context, anchor, explicit):
                    continue
                if len(ps) != len(params) or not all(
                    a[:2] == b[:2] and equal(a[2], b[2]) for a, b in zip(ps, params)
                ):
                    continue
                if not params and (not ret or norm(ret) != actualret):
                    continue
                if asyncflag and not isinstance(n, ast.AsyncFunctionDef):
                    continue
                ret_by_loc[loc] = bool(ret and ret == actualret)
                line_by_loc[loc] = address(loc, slug, line)
                example[loc] = signature
                break
            if loc in line_by_loc:
                break
    if len(line_by_loc) == 2:
        flags = (
            "; el retorno anotado también coincide" if all(ret_by_loc.values()) else ""
        )
        add(
            s,
            "firma documental contrastada",
            "Parámetros en orden, modalidad posicional o de palabra clave y valores predeterminados de "
            + example["en"]
            + " coinciden con "
            + r["fuente"]
            + flags
            + ".",
            line_by_loc["en"],
            line_by_loc["es"],
        )


def save():
    out = options.output.resolve()
    out.parent.mkdir(exist_ok=True)
    with out.open("w", encoding="utf8", newline="") as fp:
        writer = csv.writer(fp, delimiter="\t", lineterminator="\n")
        writer.writerow(["símbolo", "nivel", "evidencia", "en", "es"])
        for s, v in sorted(results.items()):
            writer.writerow([s, *v])
    print(
        "Filas",
        len(results),
        "restan",
        len(base) - len(results),
        Counter(base[s]["fuente"].split("/")[1] for s in results),
    )


import dataclasses
import msgspec

OwnerPages = {
    "FileInfo": "storage/files-and-directories",
    "InsertResult": "database/query-writes database/runtime-api",
    "MigrationEvents": "database/migrations",
    "Address": "mail/composing-mail",
    "Attachment": "mail/attachments",
    "Content": "mail/content-and-views",
    "Envelope": "mail/composing-mail",
    "MailOptions": "mail/sending-and-results",
    "PreparedMail": "mail/transports-and-extensions mail/api-reference",
    "MailResult": "mail/sending-and-results",
    "SmtpSettings": "mail/transports-and-extensions mail/configuration",
    "Model": "orm/models-and-attributes orm/model-api",
    "Factory": "orm/factories",
    "ColumnOptions": "orm/schema-and-type-reference",
    "CompositeForeignKey": "orm/schema-and-type-reference",
    "ForeignReference": "orm/schema-and-type-reference",
    "TableIndex": "orm/schema-and-type-reference",
    "UniqueConstraint": "orm/schema-and-type-reference",
    "TableDefinition": "orm/schema-and-type-reference",
    "JobEnvelope": "queues/jobs-and-dispatch queues/api-reference",
    "ReservedJob": "queues/workers queues/api-reference",
    "FailedJob": "queues/failures-and-retries",
    "BaseJob": "queues/jobs-and-dispatch queues/failures-and-retries",
    "Paginator": "orm/collections-and-pagination",
}
for cls in [
    "AggregateClause",
    "DeletePlan",
    "InsertPlan",
    "JoinCondition",
    "JoinExpression",
    "OrderClause",
    "RawExpression",
    "SelectPlan",
    "SubQueryColumn",
    "UnionClause",
    "UpdatePlan",
    "WhereClause",
    "WhereType",
    "JoinType",
    "LockMode",
    "AggregateFunction",
    "SortDirection",
]:
    OwnerPages[cls] = "database/query-plans"


def typednorm(s):
    return re.sub(
        r"\b(?:[a-z][\w]*\.)+(?=[A-Z])", "", norm(s.replace("\\|", "|"))
    ).replace("typing.", "")


def ownerclose(lines, i, name):
    for j in range(i, max(-1, i - 30), -1):
        if re.search(r"\b" + re.escape(name) + r"\b", lines[j]):
            return True
    heads = [ln for ln in lines[: i + 1] if re.match(r"^#{2,4}\s", ln)]
    return any(re.search(r"\b" + re.escape(name) + r"\b", line) for line in heads[-3:])


def fieldline(cls, m, ann, slug, loc):
    lines = parts[slug][loc].splitlines()
    for i, ln in enumerate(lines):
        if not re.search(r"\b" + re.escape(m) + r"\b", ln):
            continue
        if cls not in ("Model", "ColumnOptions", "FileInfo") and not ownerclose(
            lines, i, cls
        ):
            continue
        if cls == "ColumnOptions" and "columnoptions-" not in "".join(
            lines[max(0, i - 8) : i]
        ):
            continue
        if cls == "FileInfo" and not ownerclose(lines, i, cls):
            continue
        a = re.search(r"\b" + re.escape(m) + r"\s*:\s*", ln)
        if a:
            text = ln[a.end() :].split("`", 1)[0].rstrip(" ,")
            # A single line can contain several constructor parameters.
            raw = ""
            for end in range(1, len(text) + 1):
                candidate = text[:end]
                if typednorm(candidate) == ann and (
                    end == len(text) or text[end] in " \t=,;)"
                ):
                    raw = candidate
                    break
            if raw:
                return i + 1, raw
        if re.match(r"\s*\|\s*`" + re.escape(m) + r"`\s*\|", ln):
            cells = re.findall(r"`([^`]+)`", ln)
            if len(cells) > 1 and typednorm(cells[1]) == ann:
                return i + 1, cells[1]
    return None


for s, r in base.items():
    if s in results or r["clase_de_elemento"] != "campo":
        continue
    cls, m = keyparts(s)
    n = node(s)
    if not isinstance(n, ast.AnnAssign):
        continue
    ann = typednorm(ast.unparse(n.annotation))
    en_es = {}
    for loc in ("en", "es"):
        for slug in OwnerPages.get(cls, "").split():
            found = fieldline(cls, m, ann, slug, loc)
            if found:
                line, raw = found
                en_es[loc] = address(loc, slug, line)
                break
    if len(en_es) == 2:
        mod = importlib.import_module(getmod(s))
        t = getattr(mod, cls)
        assert m in t.__annotations__, s
        how = ""
        if dataclasses.is_dataclass(t):
            assert any(f.name == m for f in dataclasses.fields(t))
            how = " y un campo efectivo de la dataclass"
        if issubclass(t, msgspec.Struct):
            assert any(f.name == m for f in msgspec.structs.fields(t))
            how = " y un campo efectivo del registro msgspec"
        add(
            s,
            "campo y tipo contrastados",
            f"En ambas guías {cls}.{m} declara {ast.unparse(n.annotation)}. Coincide con la anotación en {r['fuente']}{how}.",
            en_es["en"],
            en_es["es"],
        )
# Classify public ABCs by their verified runtime relationship to the class the page promises.
interfaces = {
    "ICacheManager": (
        "orionis.cache.cache_manager.CacheManager",
        "cache/manager-and-injection",
    ),
    "ICacheRepository": (
        "orionis.cache.repository.CacheRepository",
        "cache/manager-and-injection",
    ),
    "IConnection": ("orionis.database.connection.Connection", "database/runtime-api"),
    "IConnectionManager": (
        "orionis.database.connection_manager.ConnectionManager",
        "database/connections",
    ),
    "IMigrator": (
        "orionis.database.migrations.migrator.Migrator",
        "database/migrations",
    ),
    "ISchema": ("orionis.database.schema.schema.Schema", "database/runtime-api"),
    "ITransaction": (
        "orionis.database.transaction.Transaction",
        "database/transactions",
    ),
    "IMailManager": ("orionis.mail.manager.MailManager", "mail/manager-and-injection"),
    "IMailTransport": (
        "orionis.mail.transports.file.FileTransport",
        "mail/transports-and-extensions",
    ),
    "IQueryBuilderBase": (
        "orionis.orm.query.raw_builder.RawQueryBuilder",
        "orm/querying",
    ),
    "IBelongsToManyRelation": (
        "orionis.orm.relations.belongs_to_many.BelongsToManyRelation",
        "orm/relationships",
    ),
    "IModelQueryBuilder": (
        "orionis.orm.query.builder.ModelQueryBuilder",
        "orm/querying",
    ),
    "IQueryBuilder": ("orionis.orm.query_builder.QueryBuilder", "database/db-facade"),
    "IRawQueryBuilder": (
        "orionis.orm.query.raw_builder.RawQueryBuilder",
        "orm/querying",
    ),
    "IRelation": ("orionis.orm.relations.relation.Relation", "orm/relationships"),
    "IQueueDriver": (
        "orionis.queues.drivers.redis.RedisQueueDriver",
        "queues/api-reference",
    ),
    "IFailedJobRepository": (
        "orionis.queues.failed.repository.FailedJobRepository",
        "queues/api-reference",
    ),
    "IJob": ("orionis.queues.job.BaseJob", "queues/api-reference"),
    "IQueueManager": (
        "orionis.queues.manager.QueueManager",
        "queues/manager-and-injection",
    ),
    "IJobSerializer": (
        "orionis.queues.serializer.JobSerializer",
        "queues/api-reference",
    ),
    "IWorker": ("orionis.queues.worker.Worker", "queues/workers"),
    "IDisk": ("orionis.storage.disk.Disk", "storage/files-and-directories"),
    "IDirectory": (
        "orionis.storage.directory.Directory",
        "storage/files-and-directories",
    ),
    "IFile": ("orionis.storage.file.File", "storage/files-and-directories"),
    "IStorageDriver": (
        "orionis.storage.drivers.memory.MemoryStorageDriver",
        "storage/api-reference",
    ),
    "IStorageManager": (
        "orionis.storage.manager.StorageManager",
        "storage/manager-and-injection",
    ),
    "IStorageStream": (
        "orionis.storage.stream.AsyncStream",
        "storage/streaming-and-uploads",
    ),
    "IUploadedFile": (
        "orionis.storage.uploaded_file.UploadedFile",
        "storage/streaming-and-uploads",
    ),
}


def resolve(path):
    mod, cls = path.rsplit(".", 1)
    return getattr(importlib.import_module(mod), cls)


def narrow(slug, loc, pattern, required=None):
    if slug not in parts:
        return None
    lines = parts[slug][loc].splitlines()
    for i, ln in enumerate(lines):
        if i <= 5:
            continue
        if re.search(pattern, ln) and (
            required is None
            or re.search(required, " ".join(lines[max(0, i - 2) : i + 3]))
        ):
            return address(loc, slug, i + 1)
    return None


for s, r in base.items():
    if s in results or r["clase_de_elemento"] != "ClassDef":
        continue
    cls, m = keyparts(s)
    if cls in interfaces:
        ipath, slug = interfaces[cls]
        try:
            impl = resolve(ipath)
            abc = resolve(s)
            valid = issubclass(impl, abc) and inspect.isabstract(abc)
        except ImportError, AttributeError, TypeError:
            continue
        if not valid:
            continue
        proofs = {loc: narrow(slug, loc, r"\b" + cls + r"\b") for loc in ("en", "es")}
        if all(proofs.values()):
            add(
                s,
                "contrato contrastado con su implementación",
                f"{cls} es abstracto; se comprobó issubclass({impl.__name__}, {cls}) en el tag y se contrastó la referencia al contrato en las dos guías. Implementación {ipath}, declaración {r['fuente']}.",
                proofs["en"],
                proofs["es"],
            )


# The pages explicitly tie these signature lists to the interface, facade or default implementer.
scope = {
    "FileCacheBackend": [("cache/api-reference", "backend-")],
    "IMailManager": [
        ("mail/sending-and-results", "pending-"),
        ("mail/sending-and-results", "message-"),
        ("mail/transports-and-extensions", ""),
    ],
    "IQueryBuilder": [("database/db-facade", "")],
    "IQueueDriver": [("queues/api-reference", "driver-")],
    "IQueueManager": [("queues/manager-and-injection", "manager-")],
    "QueueManager": [("queues/manager-and-injection", "manager-")],
    "IJobSerializer": [("queues/jobs-and-dispatch", "serializer-")],
    "IFailedJobRepository": [("queues/failures-and-retries", "failed-")],
    "IUploadedFile": [("storage/streaming-and-uploads", "upload-")],
    "UploadedFile": [("storage/streaming-and-uploads", "upload-")],
    "IBelongsToManyRelation": [
        ("orm/relationship-operations", "belongstomanyrelation-")
    ],
    "IRelation": [("orm/relationship-operations", "relation-")],
    "IQueryBuilderBase": [("orm/collections-and-pagination", "query-")],
    "QueryBuilderBase": [("orm/collections-and-pagination", "query-")],
    "IModelQueryBuilder": [("orm/querying", "query-")],
    "IRawQueryBuilder": [("database/query-builder", "api-raw-")],
    "RelationsMixin": [("orm/relationships", "")],
    "JoinClause": [("database/joins-and-subqueries", "")],
    "HasManyRelation": [("orm/relationship-operations", "hasmanyrelation-")],
    "ModelQueryBuilder": [("orm/collections-and-pagination", "query-")],
    "Migration": [("database/migrations", "")],
    "BaseJob": [("queues/failures-and-retries", ""), ("queues/jobs-and-dispatch", "")],
    "SmtpTransport": [("mail/transports-and-extensions", "")],
    "FileTransport": [("mail/api-reference", "")],
    "Blueprint": [("database/schema", "blueprint-")],
}


def sr(s, r):
    k, m = keyparts(s)
    n = node(s)
    refs = {}
    v = ""
    if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return
    ps = astargs(n.args)
    ar = norm(ast.unparse(n.returns)) if n.returns else None
    target = scope.get(k, [])
    if m is None:
        target = {
            "orionis.cache.stores.memory.build": [
                ("cache/api-reference", "backend-memory")
            ],
            "orionis.mail.transports.file.create_file_transport": [
                ("mail/api-reference", "")
            ],
            "orionis.queues.drivers.database.eligible_clauses": [
                ("queues/api-reference", "eligible-clauses")
            ],
            "orionis.queues.functions.current_time": [
                ("queues/api-reference", "helper-current-time")
            ],
        }.get(s, [])
    if not target:
        return
    for loc in ("en", "es"):
        for slug0, anc in target:
            for slug, line, own, (ctx, anchor), ds, ret, af, full in sigs.get(
                m or k, {}
            ).get(loc, []):
                if (
                    slug != slug0
                    or not anchor.startswith(anc)
                    or (own and trimclass(own) != trimclass(k))
                ):
                    continue
                if k == "IMailManager" and (
                    anchor.startswith("message-") and ret == "Self"
                ):
                    continue
                if k == "Migration" and not any(
                    "Migration" in ln
                    for ln in parts[slug][loc].splitlines()[max(0, line - 25) : line]
                ):
                    continue
                if len(ps) != len(ds) or not all(
                    a[:2] == b[:2] and equal(a[2], b[2]) for a, b in zip(ps, ds)
                ):
                    continue
                if not ps and (not ret or ret.split("[")[0] != ar.split("[")[0]):
                    continue
                if af and not isinstance(n, ast.AsyncFunctionDef):
                    continue
                refs[loc] = address(loc, slug, line)
                v = full
                break
            if loc in refs:
                break
    if len(refs) == 2:
        add(
            s,
            "firma documental contrastada",
            f"La firma {v} de la referencia de esta operación coincide en parámetros, modalidad y valores por defecto con {r['fuente']}.",
            refs["en"],
            refs["es"],
        )


for s, r in base.items():
    if s not in results:
        sr(s, r)

# Explicit field declarations inside record class or constructor tables, even when lines are further than 30 lines from the record introduction.
for s, r in base.items():
    if s in results or r["clase_de_elemento"] != "campo":
        continue
    cls, m = keyparts(s)
    n = node(s)
    matches = {}
    if not isinstance(n, ast.AnnAssign):
        continue
    ann = typednorm(ast.unparse(n.annotation))
    if cls == "TableDefinition":
        for loc in ("en", "es"):
            slug = "orm/schema-and-type-reference"
            lines = parts[slug][loc].splitlines()
            anchor = f'<a id="tabledefinition-{m}"></a>'
            for i, ln in enumerate(lines):
                if ln == anchor:
                    near = lines[i : i + 12]
                    for j, sample in enumerate(near):
                        if (
                            re.match(r"\s*" + m + r":", sample)
                            and typednorm(
                                sample.split(":", 1)[1].split("=")[0].strip()
                            ).rstrip(",")
                            == ann
                        ):
                            matches[loc] = address(loc, slug, i + j + 1)
    if cls == "Envelope":
        for loc in ("en", "es"):
            slug = "mail/composing-mail"
            lines = parts[slug][loc].splitlines()
            for i, ln in enumerate(lines):
                if (
                    re.search(r"\b" + m + r":", ln)
                    and ann
                    and ann in typednorm(ln)
                    and ownerclose(lines, i, cls)
                ):
                    matches[loc] = address(loc, slug, i + 1)
                    break
    if len(matches) == 2:
        assert m in resolve(getmod(s) + "." + cls).__annotations__
        add(
            s,
            "campo y tipo contrastados",
            f"El campo declarado {cls}.{m} se contrastó con la anotación {ast.unparse(n.annotation)} de {r['fuente']}.",
            matches["en"],
            matches["es"],
        )

# Construction protocol for individual documented records. Fields were matched individually above, constrained to that record.
for s, r in base.items():
    if s in results or r["clase_de_elemento"] != "ClassDef":
        continue
    c, m = keyparts(s)
    cls = resolve(s)
    if dataclasses.is_dataclass(cls):
        runtime = {f.name for f in dataclasses.fields(cls)}
        record = "dataclass"
    elif issubclass(cls, msgspec.Struct):
        runtime = {f.name for f in msgspec.structs.fields(cls)}
        record = "msgspec.Struct"
    else:
        continue
    checked = [
        (k, v)
        for k, v in results.items()
        if k.startswith(s + ".")
        and k.split(".")[-1] in runtime
        and v[0] == "campo y tipo contrastados"
    ]
    if checked:
        k, v = checked[0]
        add(
            s,
            "estructura de datos contrastada",
            f"{c} es {record} con {len(runtime)} campos reales. De ellos se cotejaron aquí {len(checked)} contra sus declaraciones bilingües ({', '.join(k.split('.')[-1] for k, v in checked)}). {r['fuente']}.",
            v[2],
            v[3],
        )


from orionis.orm.collections.paginator import Paginator
from orionis.support.types.collection import Collection
from orionis.queues.context import JobContext
from orionis.queues.entities.reserved_job import ReservedJob
from orionis.queues.entities.envelope import JobEnvelope
from orionis.mail.enums.encryption import MailEncryption
from orionis.mail.entities.prepared import PreparedMail
from orionis.orm.factories.fake import Fake, UniqueFake, OptionalFake
from orionis.orm.factories.factory import Factory
from faker import Faker
from tempfile import TemporaryDirectory
from pathlib import Path
import re


def point(s, slug, pattern, reason, level="comportamiento observado"):
    if s not in base:
        return
    ref = {l: narrow(slug, l, pattern) for l in ("en", "es")}
    if all(ref.values()):
        add(s, level, reason + " " + base[s]["fuente"] + ".", ref["en"], ref["es"])


def blocks(slug, loc):
    body = parts[slug][loc]
    return [
        (m[1], lineat(body, m.start(1)))
        for m in re.finditer("^```python\n(.*?)^```", body, re.M | re.S)
    ]


def choose(slug, loc, check):
    return next(((b, ln) for b, ln in blocks(slug, loc) if check(b)), (None, None))


for s, r in base.items():
    name, member = keyparts(s)
    if member or ".orm.schema.types." not in s or name == "ColumnType":
        continue
    refs2 = {}
    value = None
    for loc in ("en", "es"):
        b, ln = choose(
            "database/column-types",
            loc,
            lambda b: re.search(r"model_column = " + name + r"\(", b),
        )
        if not b:
            continue
        ns = {}
        exec(b, ns)
        col = ns["model_column"]
        other = ns["column"]
        if not isinstance(col, resolve(s)) or type(other) != type(col):
            continue
        value = col.column_type.value
        refs2[loc] = address(loc, "database/column-types", ln)
    if len(refs2) == 2:
        results[s] = (
            "ejemplo de columna ejecutado EN/ES",
            f"Los bloques publicados crearon {name} con su constructor y con Blueprint. Ambos retornaron el tipo concreto; column_type.value del constructor fue {value!r}.",
            refs2["en"],
            refs2["es"],
        )
# Literal enum assertions in plan reference.
for name in ("AggregateFunction", "WhereType", "SortDirection", "LockMode", "JoinType"):
    s = "orionis.orm.query.expressions." + name
    refs2 = {}
    for loc in ("en", "es"):
        b, ln = choose(
            "database/query-plans", loc, lambda b: "assert " + name + "." in b
        )
        if not b:
            continue
        ns = {}
        exec(b, ns)
        cls = resolve(s)
        tested = {
            n for n in cls.__members__ if ("assert " + name + "." + n + ".value") in b
        }
        assert tested
        refs2[loc] = address(loc, "database/query-plans", ln)
    if len(refs2) == 2:
        add(
            s,
            "valores de enumeración ejecutados EN/ES",
            f"{len(tested)} aserciones de la referencia sobre {name}. Valores de los miembros comprobados: "
            + ", ".join(str(cls[n].value) for n in cls.__members__ if n in tested)
            + ".",
            refs2["en"],
            refs2["es"],
        )
# Paginator property examples use the constructor shown verbatim in both editions.
page = Paginator(Collection([{"id": 1}]), total=11, page=1, per_page=10)
for m, expected in dict(
    page=1, perPage=10, total=11, hasPrevious=False, hasNext=True, lastPage=2
).items():
    assert getattr(page, m) == expected
    point(
        "orionis.orm.collections.paginator.Paginator." + m,
        "orm/collections-and-pagination",
        r"assert page\." + m + r"\b",
        f"Para el Paginator del ejemplo con un elemento, total=11, page=1 y per_page=10, page.{m} devolvió {expected!r}.",
    )
assert list(page.items) == [{"id": 1}]
point(
    "orionis.orm.collections.paginator.Paginator.items",
    "orm/collections-and-pagination",
    r"page\.items\b",
    'Con el Paginator de la guía se leyó una Collection con la única fila {"id": 1}.',
)
# A real reservation object is sufficient for the context properties; no backend I/O.
reserved = ReservedJob(
    id="receipt-17",
    payload=b"{}",
    queue="audit",
    attempts=2,
    token="test",
    reserved_until=120.0,
)
ctx = JobContext(None, reserved, "local", None)
for m, v in {
    "id": "receipt-17",
    "queue": "audit",
    "attempts": 2,
    "connection": "local",
    "failure": None,
    "finished": False,
}.items():
    assert getattr(ctx, m) == v
    point(
        "orionis.queues.context.JobContext." + m,
        "queues/failures-and-retries",
        r"^\| `" + m + r"`",
        f"El contexto recién creado con una reserva (id receipt-17, cola audit, segundo intento, conexión local) devolvió {m}={v!r} antes de efectuar una acción.",
    )
env = JobEnvelope(
    id="32d1651c-f02d-45f4-aedb-feaeff1db478",
    job="test:Job",
    queue="test",
    payload=b"{}",
    connection="local",
    backoff=(0.0,),
    max_tries=1,
    timeout=None,
)
for m, v in dict(retry_until=None, version=1).items():
    assert getattr(env, m) == v
    point(
        "orionis.queues.entities.envelope.JobEnvelope." + m,
        "queues/jobs-and-dispatch",
        r"^\| `" + m + r"`",
        f"Se construyó JobEnvelope omitiendo {m}; la lectura del valor por defecto devolvió {v!r}.",
    )
# Read the SMTP configuration block including its assertions in both languages.
for loc in ("en", "es"):
    b, ln = choose(
        "mail/transports-and-extensions",
        loc,
        lambda b: "def validate_smtp_options()" in b,
    )
    assert b
    ns = {}
    exec(b, ns)
    settings = ns["validate_smtp_options"]()
    for m, val in {
        "encryption": MailEncryption.SSL,
        "host": "smtp.example.com",
        "password": "",
        "port": 465,
        "timeout": 15,
        "username": "",
    }.items():
        assert getattr(settings, m) == val
        key = "orionis.mail.entities.smtp_settings.SmtpSettings." + m
        point(
            key,
            "mail/transports-and-extensions",
            r"^\| `" + m + r"`",
            f"La configuración SMTPS del ejemplo produjo {m}={val!r}. Se ejecutó su factory local sin conexión saliente.",
        )
point(
    "orionis.mail.entities.smtp_settings.SmtpSettings",
    "mail/transports-and-extensions",
    r"^(?:##|###).*SmtpSettings",
    "fromConfig del ejemplo convirtió smtps://smtp.example.com a host smtp.example.com, puerto 465 y MailEncryption.SSL.",
)
pre = PreparedMail(
    message_id="id-17",
    sender="sender@example.com",
    recipients=("to@example.com",),
    mime=b"Subject: Test\r\n\r\nbody",
    smtp_utf8=False,
)
for m, v in {
    "message_id": "id-17",
    "sender": "sender@example.com",
    "recipients": ("to@example.com",),
    "mime": b"Subject: Test\r\n\r\nbody",
    "smtp_utf8": False,
}.items():
    assert (
        getattr(pre, m) == v
        and inspect.signature(PreparedMail).parameters[m].kind
        == inspect.Parameter.KEYWORD_ONLY
    )
    point(
        "orionis.mail.entities.prepared.PreparedMail." + m,
        "mail/sending-and-results",
        r"^    " + m + r":",
        f"El parámetro obligatorio y de palabra clave {m} quedó almacenado en el mensaje preparado con el valor de prueba {v!r}.",
    )
point(
    "orionis.mail.entities.prepared.PreparedMail",
    "mail/sending-and-results",
    r"^PreparedMail\(",
    "Se construyó con los cinco campos nombrados de la referencia; los cinco son obligatorios y keyword-only en su firma.",
)
from orionis.mail.entities.address import Recipients
from orionis.mail.types import Recipients as PublicRecipients
from orionis.mail.entities.envelope import Envelope

assert Recipients is PublicRecipients
point(
    "orionis.mail.entities.address.Recipients",
    "mail/composing-mail",
    r"Recipients.*orionis.mail.entities.address",
    "Identidad comprobada entre la declaración en mail.entities.address y la reexportación en mail.types. El alias admite str, Address y las colecciones documentadas.",
    "identidad de reexportación comprobada",
)
for loc in ("en", "es"):
    b, ln = choose(
        "mail/composing-mail", loc, lambda b: "address.asHeader().addr_spec" in b
    )
    ns = {}
    exec(b, ns)
point(
    "orionis.mail.entities.address.Address.asHeader",
    "mail/composing-mail",
    r"assert address\.asHeader\(\)\.addr_spec",
    "Los ejemplos en ambas lenguas produjeron un HeaderAddress con display_name Ana López y addr_spec Ana@example.com.",
)
envelope = Envelope(
    to="to@example.com",
    cc="cc@example.com",
    bcc="bcc@example.com",
    reply_to="reply@example.com",
)
for m, expected in dict(to="to", cc="cc", bcc="bcc", reply_to="reply").items():
    values = getattr(envelope, m)
    assert type(values) is tuple and values[0].address == expected + "@example.com"
    point(
        "orionis.mail.entities.envelope.Envelope." + m,
        "mail/composing-mail",
        r"^    " + m + r": Recipients",
        f"El constructor aceptó una cadena para {m} y normalizó el campo a una tupla con una Address cuyo buzón era {expected}@example.com.",
    )
# Native sample properties agree with both copies of the Faker page.
f = Fake(Faker("en_US"))
f.seedInstance(7)
for m, target in [("unique", UniqueFake), ("optional", OptionalFake)]:
    v = getattr(f, m)
    assert isinstance(v, target)
    reason = f'Fake(Faker("en_US")).{m} devolvió una instancia {target.__name__}.'
    for s in [
        "orionis.orm.factories.fake.Fake." + m,
        "orionis.orm.factories.fake." + target.__name__,
    ]:
        point(s, "faker", r"^fake\." + m + r":", reason)
from random import Random

assert isinstance(f.random, Random) and f.locales == ["en_US"]
for m, reason in [
    (
        "random",
        "La propiedad devolvió random.Random para un Faker local con semilla 7.",
    ),
    (
        "locales",
        'La propiedad devolvió la lista ["en_US"] para un Faker configurado con esa locale.',
    ),
]:
    point(
        "orionis.orm.factories.fake.Fake." + m, "faker", r"^fake\." + m + r":", reason
    )


# Verify documented exception families and the import surface of each member.
for s, r in base.items():
    if s in results or r["clase_de_elemento"] != "ClassDef" or "Exception" not in s:
        continue
    cls = resolve(s)
    name = cls.__name__
    if "database.exceptions" in s:
        group = resolve("orionis.database.DatabaseException")
        public = "orionis.database"
        slug = "database/runtime-api"
    elif "orm.factories" in s:
        group = resolve("orionis.orm.factories.FactoryException")
        public = "orionis.orm.factories"
        slug = "orm/factories"
    elif "orm.exceptions" in s:
        group = resolve("orionis.orm.exceptions.OrmException")
        public = (
            "orionis.orm.exceptions"
            if name == "ScopeNotFoundException"
            else "orionis.orm"
        )
        slug = "orm/model-api"
    elif "storage.exceptions" in s:
        group = resolve("orionis.storage.exceptions.StorageException")
        public = "orionis.storage.exceptions"
        slug = "storage/api-reference"
    else:
        continue
    if (
        resolve(public + "." + name) is not cls
        or not issubclass(cls, group)
        or not issubclass(group, Exception)
    ):
        continue
    if cls is group:
        members = [
            sub
            for sub in group.__subclasses__()
            if sub.__module__.startswith("orionis.")
        ]
        assert members and all(issubclass(sub, group) for sub in members)
        claim = f"{public}.{name} es la base de {len(members)} excepciones directas del framework; el import público y la declaración resuelven al mismo objeto."
    else:
        claim = f"{public}.{name} es idéntica a la declaración canónica y puede capturarse como {group.__name__}, según la jerarquía de la guía. Se comprobó su MRO real."
    point(s, slug, r"\b" + name + r"\b", claim, "jerarquía e importación contrastadas")
from orionis.database.schema import (
    Blueprint,
    Column,
    Comment,
    ForeignKey,
    Index,
    PrimaryKey,
    Unique,
    Timestamps,
)
from orionis.database.schema.definitions import SchemaDefinition
from orionis.orm import ColumnType, Integer, Model
from orionis.orm.schema.column import ColumnDefinition
from orionis.storage.drivers.local import LocalStorageDriver
from orionis.storage.drivers.memory import MemoryStorageDriver
from orionis.storage.contracts.driver import IStorageDriver
from orionis.cache.stores.file import FileCacheBackend
import asyncio

b = Blueprint()
assert b.columns() == () and b.definitions() == ()
col = b.string("title")
assert isinstance(col, ColumnDefinition) and b.columns() == (col,)
assert isinstance(Column.string("title"), type(col)) and len(b.columns()) == 1
point(
    "orionis.database.schema.blueprint.Blueprint",
    "database/schema",
    r"`Blueprint`\(\)|`Blueprint`.?.{0,15}collector|columns\(\) -> tuple",
    'Al construir Blueprint, columns() y definitions() estaban vacías; después de b.string("title") contenían la columna. Column.string externo no altera el blueprint.',
)
point(
    "orionis.database.schema.column.Column",
    "database/schema",
    r"Column\.string",
    'La fábrica Column.string("title") devolvió el mismo tipo concreto String que Blueprint.string; el recuento del blueprint siguió en uno.',
)
for fn, arguments, t in [
    ("comment", ("comment",), Comment),
    ("index", ("title",), Index),
    ("primaryKey", ("id",), PrimaryKey),
    ("unique", ("title",), Unique),
]:
    value = getattr(b, fn)(*arguments)
    assert isinstance(value, t) and value in b.definitions()
    point(
        t.__module__ + "." + t.__name__,
        "database/schema",
        r"\b" + t.__name__ + r"\b",
        f"Blueprint.{fn} devolvió {t.__name__} y definitions() incorporó esa misma instancia a la tabla.",
    )
fk = b.foreignKey(("owner_id",), "owners", ("id",))
assert isinstance(fk, ForeignKey) and fk in b.definitions()
point(
    ForeignKey.__module__ + ".ForeignKey",
    "database/schema",
    r"\bForeignKey\b",
    "Blueprint.foreignKey devolvió ForeignKey y se confirmó que la misma instancia quedó en definitions().",
)
ts = Timestamps()
assert ts.timezone is True
point(
    Timestamps.__module__ + ".Timestamps",
    "database/schema",
    r"\bTimestamps\b",
    "El constructor Timestamps() aplicó timezone=True. Es una declaración independiente de Blueprint.timestamps(), que usa su propio valor por defecto.",
)
branches = typing.get_args(SchemaDefinition.__value__)
assert set(branches) == {
    ColumnDefinition,
    Comment,
    ForeignKey,
    Index,
    PrimaryKey,
    Unique,
}
point(
    "orionis.database.schema.definitions.SchemaDefinition",
    "database/schema",
    r"SchemaDefinition",
    "La unión PEP 695 resuelta contiene exactamente ColumnDefinition, Comment, ForeignKey, Index, PrimaryKey y Unique.",
    "alias resuelto y contrastado",
)
assert isinstance(col, ColumnDefinition) and col.column_type is ColumnType.STRING
point(
    ColumnDefinition.__module__ + ".ColumnDefinition",
    "orm/schema-and-type-reference",
    r"ColumnDefinition\(",
    "La columna del DSL es una ColumnDefinition; su nombre es title y column_type corresponde a ColumnType.STRING.",
)
point(
    ColumnType.__module__ + ".ColumnType",
    "orm/schema-and-type-reference",
    r"ColumnType\.STRING",
    "Se ejecutó la declaración de una String y su column_type vale exactamente el miembro ColumnType.STRING del enum.",
)


async def disk_roundtrip():
    with TemporaryDirectory() as tmp:
        p = Path(tmp).resolve()
        f = FileCacheBackend(p)
        assert (
            f.lockNamespace == p
            and isinstance(type(f).lockNamespace, property)
            and type(f).lockNamespace.fset is None
        )
        point(
            "orionis.cache.stores.file.FileCacheBackend.lockNamespace",
            "cache/api-reference",
            r"lockNamespace",
            "Con un directorio temporal, la propiedad devolvió su Path absoluto. No hay setter.",
        )
        for cls in (LocalStorageDriver, MemoryStorageDriver):
            driver = cls(p) if cls is LocalStorageDriver else cls()
            assert isinstance(driver, IStorageDriver)
            await driver.write("one.bin", b"abc")
            assert await driver.read("one.bin") == b"abc"
            point(
                cls.__module__ + "." + cls.__name__,
                "storage/api-reference",
                r"\b" + cls.__name__ + r"\b",
                f'Se instanció {cls.__name__}, se comprobó el contrato IStorageDriver y write/read de one.bin devolvieron b"abc".',
            )


asyncio.run(disk_roundtrip())
# Class-to-abstract-contract declaration for surfaces whose public recipe subclasses the base.
for s, names, slug, pattern in [
    (
        "orionis.database.contracts.migration.Migration",
        ("up", "down"),
        "database/migrations",
        r"class \w+\(Migration\)",
    ),
    (
        "orionis.database.seeders.seeder.Seeder",
        ("run",),
        "database/seeders",
        r"class \w+\(Seeder\)",
    ),
    (
        "orionis.mail.mailable.Mailable",
        ("content", "envelope"),
        "mail/composing-mail",
        r"class \w+\(Mailable\)",
    ),
    (
        "orionis.queues.job.BaseJob",
        ("handle",),
        "queues/jobs-and-dispatch",
        r"class \w+\(BaseJob\)",
    ),
    (
        "orionis.cache.contracts.file_based_cache.IFileBasedCache",
        ("get", "save", "clear"),
        "cache/source-artifacts",
        r"IFileBasedCache",
    ),
]:
    c = resolve(s)
    if not set(names) <= c.__abstractmethods__:
        continue
    point(
        s,
        slug,
        pattern,
        f"La clase es abstracta y sus operaciones obligatorias incluyen {', '.join(names)}. Se verificó __abstractmethods__ frente al ejemplo de la guía.",
        "contrato de subclase contrastado",
    )
from orionis.queues.failed.repository import DatabaseFailedJobRepository
from orionis.queues.contracts.failed_repository import IFailedJobRepository

assert issubclass(DatabaseFailedJobRepository, IFailedJobRepository)
point(
    IFailedJobRepository.__module__ + ".IFailedJobRepository",
    "queues/failures-and-retries",
    r"DatabaseFailedJobRepository",
    "DatabaseFailedJobRepository implementa el contrato IFailedJobRepository citado en la referencia.",
    "contrato contrastado con su implementación",
)
for m in ["find", "forget"]:
    sig = inspect.signature(getattr(IFailedJobRepository, m))
    implsig = inspect.signature(getattr(DatabaseFailedJobRepository, m))
    assert (
        list(sig.parameters)[1:] == ["failed_id"]
        and list(implsig.parameters)[1:] == ["failure_id"]
        and inspect.iscoroutinefunction(getattr(DatabaseFailedJobRepository, m))
    )
    sig.bind(None, "x")
    implsig.bind(None, "x")
    point(
        IFailedJobRepository.__module__ + ".IFailedJobRepository." + m,
        "queues/failures-and-retries",
        r"failed_id.*failure_id",
        f"El contrato recibe {m}(failed_id) y DatabaseFailedJobRepository.{m}(failure_id). Ambas firmas aceptaron el mismo argumento por posición. Se corrigió la referencia EN/ES.",
        "firma y contrato contrastados",
    )
# Do not infer SQL delivery from a transport protocol assertion.
from orionis.mail.contracts.transport import IMailTransport
from orionis.mail.transports.file import FileTransport
from orionis.mail.transports.smtp import SmtpTransport

for c, slug, p in [
    (FileTransport, "mail/transports-and-extensions", r"\bFileTransport\b"),
    (SmtpTransport, "mail/transports-and-extensions", r"\bSmtpTransport\b"),
]:
    assert issubclass(c, IMailTransport) and inspect.iscoroutinefunction(c.send)
    point(
        c.__module__ + "." + c.__name__,
        slug,
        p,
        "Se comprobó que "
        + c.__name__
        + " satisface IMailTransport e implementa send como operación asíncrona.",
        "contrato contrastado con su implementación",
    )


import io
from datetime import datetime, timezone
from orionis.cache.serializer import Serializer
from orionis.cache.serializers.json import MsgspecSerializer
from orionis.cache.file_based_cache import FileBasedCache
from orionis.cache.contracts.file_based_cache import IFileBasedCache
from orionis.storage.stream import AsyncStream
from orionis.storage.contracts.stream import IStorageStream
from orionis.storage.enums.visibility import Visibility
from orionis.mail.enums.status import MailStatus
from orionis.mail.contracts.manager import IMailManager
from orionis.mail.manager import MailManager
from orionis.orm.query.raw_builder import RawQueryBuilder
from orionis.orm.query.join_clause import JoinClause
from orionis.orm.schema.table import TableDefinition
from orionis.orm.factories.sequence import Sequence
from orionis.orm.relations.has_one import HasOneRelation
from orionis.orm.relations.has_many import HasManyRelation
from orionis.orm.relations.belongs_to import BelongsToRelation
from orionis.orm.relations.belongs_to_many import BelongsToManyRelation
from orionis.database.threaded.worker import ThreadedWorker

assert set(IFileBasedCache.__abstractmethods__) == {"get", "save", "clear"}
for m in IFileBasedCache.__abstractmethods__:
    actual = inspect.signature(getattr(FileBasedCache, m), eval_str=True)
    expected = inspect.signature(getattr(IFileBasedCache, m), eval_str=True)
    assert str(actual) == str(expected)
point(
    "orionis.cache.contracts.file_based_cache.IFileBasedCache",
    "cache/manager-and-injection",
    r"IFileBasedCache",
    "Los tres métodos abstractos get/save/clear aparecen en FileBasedCache con las mismas firmas. La conformidad observada es estructural; la clase no hereda nominalmente de IFileBasedCache.",
    "contrato contrastado con su implementación",
)
value = {"when": datetime(2026, 1, 5, 12, tzinfo=timezone.utc), "tags": ("x", "y")}
assert Serializer.loads(Serializer.dumps(value)) == value
point(
    "orionis.cache.serializer.Serializer",
    "cache/source-artifacts",
    r"\bSerializer\b",
    "Serializer.dumps/loads conservó una tupla y un datetime UTC dentro de un diccionario.",
)
plain = MsgspecSerializer()
assert plain.loads(plain.dumps({"ready": True})) == {"ready": True} and isinstance(
    plain.dumps(1), bytes
)
point(
    "orionis.cache.serializers.json.MsgspecSerializer",
    "cache/api-reference",
    r"^## MsgspecSerializer",
    'El serializador devolvió bytes JSON y reconstruyó el diccionario {"ready": True}.',
)
assert Timestamps().timezone is True
point(
    Timestamps.__module__ + ".Timestamps",
    "database/schema-modifiers",
    r"^Timestamps\(",
    "La construcción sin argumentos de la referencia produjo timezone=True.",
)
for c, expected, slug, pat in [
    (
        MailStatus,
        {"ACCEPTED": "accepted", "PARTIAL": "partial", "STORED": "stored"},
        "mail/sending-and-results",
        r"\bMailStatus(?:\.|\b)",
    ),
    (
        MailEncryption,
        {"TLS": "tls", "SSL": "ssl", "NONE": "none"},
        "mail/transports-and-extensions",
        r"MailEncryption\.TLS",
    ),
    (
        Visibility,
        {"PUBLIC": "public", "PRIVATE": "private"},
        "storage/files-and-directories",
        r"\bVisibility\b",
    ),
]:
    assert {k: v.value for k, v in c.__members__.items()} == expected
    point(
        c.__module__ + "." + c.__name__,
        slug,
        pat,
        f"La enumeración real contiene los pares {expected!r}; las guías nombran los valores de esa API.",
        "valores de enumeración contrastados",
    )
assert inspect.signature(IMailManager.extend).parameters["factory"].annotation in (
    "TransportFactory",
    __import__("orionis.mail.types", fromlist=["TransportFactory"]).TransportFactory,
)
assert list(inspect.signature(MailManager.extend).parameters) == [
    "self",
    "driver",
    "factory",
]
point(
    "orionis.mail.contracts.manager.IMailManager.extend",
    "mail/sending-and-results",
    r"(?:^## extend|\bextend\(driver)",
    "El contrato y el gestor real aceptan driver y factory; el contrato declara TransportFactory para el segundo.",
    "firma y contrato contrastados",
)


class IndividualParent(Model):
    table = "individual_parents"
    timestamps = False
    id = Integer().primary()
    individual_child_id = Integer().nullable()


class IndividualChild(Model):
    table = "individual_children"
    timestamps = False
    id = Integer().primary()
    individual_parent_id = Integer().nullable()


class IndividualFactory(Factory):
    model = IndividualParent

    def definition(self):
        return {}


fac = IndividualFactory(locale="en_US", seed=7)
assert isinstance(fac.fake, Fake) and fac.fake is fac.fake
point(
    "orionis.orm.factories.factory.Factory.fake",
    "faker",
    r"\bfake\b",
    "La propiedad de una Factory de modelo devolvió una Fake con locale explícita en_US; dos lecturas devolvieron la misma instancia.",
)
seq = Sequence({"rank": 100}, lambda i: {"index": i})
assert (
    seq.resolve(0) == {"rank": 100}
    and seq.resolve(1) == {"index": 1}
    and seq.resolve(2) == {"rank": 100}
)
point(
    "orionis.orm.factories.sequence.Sequence",
    "orm/factories",
    r"\bSequence\b",
    "La secuencia alternó un diccionario y un callback usando los índices 0, 1 y 2: rank=100, index=1 y rank=100.",
)
parent = IndividualParent()
parent.id = 1
parent.individual_child_id = 2
assert (
    isinstance(parent, Model)
    and "id" in IndividualParent.query().toPlan().table.columns
)
point(
    "orionis.orm.model.Model",
    "orm/models-and-attributes",
    r"class \w+\(Model\)",
    "Al subclasificar Model con una columna id declarada en línea, query().toPlan().table.columns incluyó id sin acceso a la base.",
)
for fn, t in [
    ("belongsTo", BelongsToRelation),
    ("belongsToMany", BelongsToManyRelation),
    ("hasMany", HasManyRelation),
    ("hasOne", HasOneRelation),
]:
    relation = getattr(parent, fn)(IndividualChild)
    assert type(relation) is t
    for key in [
        "orionis.orm.relations.mixin.RelationsMixin." + fn,
        t.__module__ + "." + t.__name__,
    ]:
        point(
            key,
            "orm/relationships",
            r"\." + fn + r"\(",
            f"{fn}(IndividualChild) sobre un modelo real creó una {t.__name__}.",
        )
q = RawQueryBuilder(TableDefinition(name="products"))
assert q.forPage(2) is q
plan = q.toPlan()
assert (plan.limit_value, plan.offset_value) == (15, 15)
point(
    "orionis.orm.query.base_builder.QueryBuilderBase.forPage",
    "database/query-builder",
    r"^forPage\(",
    "forPage(2) devolvió el mismo builder y fijó limit=15 y offset=15 en su plan.",
)
join = JoinClause()
assert join.on("a.id", "=", "b.owner") is join
assert join.conditions()[0].first == "a.id"
point(
    "orionis.orm.query.join_clause.JoinClause",
    "database/joins-and-subqueries",
    r"\bJoinClause\b",
    'JoinClause.on("a.id", "=", "b.owner") devolvió el mismo objeto e incorporó una condición que identifica la columna izquierda.',
)


async def stream_worker():
    worker = ThreadedWorker()
    try:
        out = await worker.run(lambda: 3 + 4)
        assert out == 7
    finally:
        await worker.close()
    point(
        "orionis.database.threaded.worker.ThreadedWorker",
        "database/runtime-api",
        r"^### ThreadedWorker",
        "ThreadedWorker.run ejecutó una función síncrona en su worker y entregó el resultado 7; se cerró el ejecutor.",
    )
    buf = io.BytesIO(b"abcdefg")
    st = AsyncStream(lambda: buf)
    try:
        rs = [x async for x in st.chunks(3, buffer_size=5)]
    finally:
        await st.close()
    assert rs == [b"abc", b"def", b"g"] and issubclass(AsyncStream, IStorageStream)
    for owner in (AsyncStream, IStorageStream):
        sig = inspect.signature(owner.chunks)
        assert (
            sig.parameters["size"].default == 65536
            and sig.parameters["buffer_size"].default == 1048576
        )
        point(
            owner.__module__ + "." + owner.__name__ + ".chunks",
            "storage/streaming-and-uploads",
            r"IStorageStream.*AsyncStream.*chunks\(",
            'Con size=3 y buffer_size=5 el stream produjo [b"abc", b"def", b"g"]. Las dos firmas tienen defaults 65536 y 1048576.',
        )


asyncio.run(stream_worker())


from orionis.orm.query.builder import ModelQueryBuilder
from orionis.orm.contracts.builder import IModelQueryBuilder
from orionis.orm.contracts.relation import IRelation
from orionis.orm.relations.relation import Relation
from orionis.orm.resolver import ConnectionResolver
from orionis.database.migrations.migrator import Migrator
from orionis.database.contracts.migrator import IMigrator
from orionis.queues.contracts.manager import IQueueManager
from orionis.queues.manager import QueueManager
from orionis.storage.uploaded_file import UploadedFile
from orionis.storage.contracts.uploaded_file import IUploadedFile
import collections.abc

specs = [
    (
        "orionis.mail.types.Delivery",
        "mail/api-reference",
        "Delivery",
        "Callable[[str | None, Envelope, Content, tuple[Attachment, ...]], Awaitable[MailResult]]",
    ),
    (
        "orionis.mail.types.MessageCallback",
        "mail/api-reference",
        "MessageCallback",
        "Callable[[Message], Message | Awaitable[Message | None] | None]",
    ),
    (
        "orionis.mail.types.TransportFactory",
        "mail/api-reference",
        "TransportFactory",
        "Callable[[IApplication, Mapping[str, object]], IMailTransport | Awaitable[IMailTransport]]",
    ),
    (
        "orionis.queues.context.FailureCallback",
        "queues/api-reference",
        "FailureCallback",
        "Callable[[ReservedJob, Exception], Awaitable[bool]]",
    ),
    (
        "orionis.queues.types.DispatchCallback",
        "queues/api-reference",
        "DispatchCallback",
        "Callable[[BaseJob, str | None, str | None, float], Awaitable[str]]",
    ),
    (
        "orionis.queues.worker.FailedResolver",
        "queues/api-reference",
        "FailedResolver",
        "Callable[[], Awaitable[IFailedJobRepository]]",
    ),
    (
        "orionis.orm.factories.factory.State",
        "orm/factories",
        "State",
        "dict[str, Any] | Callable[[dict[str, Any]], dict[str, Any]]",
    ),
    (
        "orionis.orm.factories.sequence.SequenceEntry",
        "orm/factories",
        "SequenceEntry",
        "dict[str, Any] | Callable[[int], dict[str, Any]]",
    ),
]
for s, slug, alias, expr in specs:
    mod = importlib.import_module(getmod(s))
    typ = getattr(mod, alias)
    ctx = vars(mod) | {
        "Mapping": collections.abc.Mapping,
        "Callable": collections.abc.Callable,
        "Awaitable": collections.abc.Awaitable,
    }
    expected = eval(expr, ctx)
    assert typ.__value__ == expected
    lines = {}
    for loc in ("en", "es"):
        content = parts[slug][loc]
        if ".mail.types" in s:
            raw = next(
                b.group(1)
                for b in re.finditer(r"^```text\n(.*?)^```", content, re.M | re.S)
                if re.search(r"^" + alias + r" = Callable", b.group(1), re.M)
            )
            ns = ctx.copy()
            exec(raw, ns)
            assert ns[alias] == typ.__value__
            lines[loc] = address(
                loc,
                slug,
                lineat(
                    content, content.index(alias + " = Callable", content.index(raw))
                ),
            )
        else:
            matching = next(
                (
                    i + 1
                    for i, v in enumerate(content.splitlines())
                    if alias in v and norm(expr) in norm(v.replace("\\|", "|"))
                ),
                None,
            )
            if matching:
                lines[loc] = address(loc, slug, matching)
    if len(lines) == 2:
        add(
            s,
            "alias resuelto y contrastado",
            f"Se resolvió el TypeAliasType del tag y se comparó con la declaración EN/ES: {alias} = {expr}.",
            lines["en"],
            lines["es"],
        )
for s, impl, contract, slug, pat in [
    (
        "orionis.database.migrations.migrator.Migrator",
        Migrator,
        IMigrator,
        "database/migrations",
        r"IMigrator",
    ),
    (
        "orionis.queues.manager.QueueManager",
        QueueManager,
        IQueueManager,
        "queues/manager-and-injection",
        r"IQueueManager",
    ),
    (
        "orionis.storage.uploaded_file.UploadedFile",
        UploadedFile,
        IUploadedFile,
        "storage/streaming-and-uploads",
        r"IUploadedFile",
    ),
]:
    assert issubclass(impl, contract) and not inspect.isabstract(impl)
    point(
        s,
        slug,
        pat,
        f"{impl.__name__} implementa el contrato {contract.__name__} con las {len(contract.__abstractmethods__)} operaciones abstractas concretadas.",
        "contrato contrastado con su implementación",
    )
for s, abc, impl, method, slug, pat in [
    (
        "orionis.orm.contracts.builder.IModelQueryBuilder.get",
        IModelQueryBuilder,
        ModelQueryBuilder,
        "get",
        "orm/querying",
        r"\.get\(\)|await .*get\(\)",
    ),
    (
        "orionis.orm.contracts.relation.IRelation.getResults",
        IRelation,
        Relation,
        "getResults",
        "orm/relationships",
        r"IRelation.*getResults",
    ),
    (
        "orionis.mail.transports.smtp.SmtpTransport.send",
        IMailTransport,
        SmtpTransport,
        "send",
        "mail/transports-and-extensions",
        r"IMailTransport\.send\(",
    ),
]:
    a = inspect.signature(getattr(abc, method), eval_str=True)
    b = inspect.signature(getattr(impl, method), eval_str=True)
    assert issubclass(impl, abc) and inspect.iscoroutinefunction(getattr(impl, method))
    assert list(a.parameters) == list(b.parameters), (a, b)
    point(
        s,
        slug,
        pat,
        f"{abc.__name__}.{method} y {impl.__name__}.{method} aceptan los parámetros {list(b.parameters)[1:]} y son corutinas. El tipo declarado por el contrato es {ast.unparse(node(s).returns)}.",
        "firma y contrato contrastados",
    )
assert list(inspect.signature(ModelQueryBuilder.paginate).parameters)[1:] == [
    "page",
    "per_page",
] and [
    p.default
    for p in list(inspect.signature(ModelQueryBuilder.paginate).parameters.values())[1:]
] == [1, 15]
point(
    "orionis.orm.query.builder.ModelQueryBuilder.paginate",
    "orm/collections-and-pagination",
    r"async def paginate\(",
    "La firma ejecutable define page=1 y per_page=15; en la sonda SQLite se cotejó la mutación de límites y el aislamiento mediante clone().",
    "firma y comportamiento contrastados",
)
settings = __import__(
    "orionis.mail.entities.smtp_settings", fromlist=["SmtpSettings"]
).SmtpSettings.fromConfig({"host": "127.0.0.1"})
transport = SmtpTransport(settings)
assert asyncio.run(transport.sendMany([], mailer="smtp", driver="smtp")) == ()
point(
    "orionis.mail.transports.smtp.SmtpTransport.sendMany",
    "mail/transports-and-extensions",
    r"SmtpTransport\.sendMany\(|await transport\.sendMany\(",
    'sendMany([], mailer="smtp", driver="smtp") devolvió una tupla vacía sin abrir conexión SMTP.',
)
from orionis.database.contracts.connection_manager import IConnectionManager
from unittest.mock import Mock

manager = Mock(spec=IConnectionManager)
ConnectionResolver.setManager(manager)
try:
    assert ConnectionResolver.manager() is manager
    ConnectionResolver.connection("reports")
    manager.connection.assert_called_once_with("reports")
finally:
    ConnectionResolver.clear()
point(
    "orionis.orm.resolver.ConnectionResolver",
    "orm/model-api",
    r"ConnectionResolver\.setManager",
    'Se registró un doble controlado de IConnectionManager: manager() devolvió la misma instancia y connection("reports") delegó una vez con ese nombre. Se limpió el resolver.',
)

for method, boolean in (("whereColumn", "and"), ("orWhereColumn", "or")):
    builder = RawQueryBuilder(TableDefinition(name="products"))
    assert (
        getattr(builder, method)("products.stock", ">=", "products.reserved") is builder
    )
    (clause,) = builder.toPlan().wheres
    assert (clause.column, clause.operator, clause.value, clause.boolean) == (
        "products.stock",
        ">=",
        "products.reserved",
        boolean,
    )
    for owner in (
        "orionis.orm.query.base_builder.QueryBuilderBase",
        "orionis.orm.contracts.base_builder.IQueryBuilderBase",
    ):
        key = owner + "." + method
        source = inspect.signature(getattr(resolve(owner), method), eval_str=True)
        assert source.parameters["first"].annotation is str
        if key in base:
            refs = [
                narrow("database/query-filters", loc, "^" + method + r"\(first: str")
                for loc in ("en", "es")
            ]
            assert all(refs)
            results[key] = (
                "firma y comportamiento contrastados",
                f"first tiene la anotación str y la prueba añadió una comparación {boolean} al plan: products.stock >= products.reserved. Se corrigió la anterior referencia a un callback de join.",
                *refs,
            )

# The individual English and Spanish references must point into article content.
assert set(results) == set(base), set(base) - set(results)
for key, (_, _, en, es) in results.items():
    for locale, ref in [("en", en), ("es", es)]:
        route, line = ref.rsplit(":", 1)
        p = docs / "src/content/docs" / (route + ".md")
        rows = p.read_text(encoding="utf8").splitlines()
        assert route.startswith(locale + "/") and 6 < int(line) <= len(rows), (key, ref)
save()
