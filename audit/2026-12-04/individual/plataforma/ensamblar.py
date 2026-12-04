"""Join runtime observations and bilingual references from the same inventory."""

from pathlib import Path
import os, re, json, ast, csv, collections
from functools import lru_cache
from tempfile import NamedTemporaryFile

BASE = Path(__file__).resolve().parents[4]
D = BASE / "audit/2026-12-04/individual"
TMP = Path(os.environ["ORIONIS_DOCS_PROBE_DIR"])
docs = BASE / "src/content/docs"
chosen = {
    r["símbolo"]
    for r in csv.DictReader(
        (D / "pendientes-iniciales.tsv").open(encoding="utf8"), delimiter="\t"
    )
    if r["símbolo"].startswith(
        tuple(
            "orionis." + m + "."
            for m in "foundation environment introspection container aio background".split()
        )
        + ("env ",)
    )
}


@lru_cache(None)
def lines(route):
    return (docs / (route + ".md")).read_text("utf8").splitlines()


def pick_assert(r, name):
    page, no = r.rsplit(":", 1)
    ls = lines(page)
    snippet = []
    for l in ls[int(no) - 1 :]:
        if l.startswith("```"):
            break
        snippet.append(l)
    tree = ast.parse("\n".join(snippet))
    found = next(
        (
            n
            for n in ast.walk(tree)
            if isinstance(n, ast.Assert)
            and any(
                (isinstance(v, ast.Attribute) and v.attr == name)
                or (isinstance(v, ast.Name) and v.id == name)
                for v in ast.walk(n)
            )
        ),
        None,
    )
    if found:
        return (int(no) + found.lineno - 1, ast.unparse(found.test))
    return None


def get_ref(allrefs, name):
    for r in allrefs:
        a = pick_assert(r, name)
        if a:
            return r.rsplit(":", 1)[0] + ":" + str(a[0]), a[1]
    return allrefs[0], None


assembled = {}
for lang in ("en", "es"):
    refs = {}
    for p in sorted(TMP.glob(lang + "-*/refs.json")):
        for sy, items in json.loads(p.read_text()).items():
            refs.setdefault(sy, []).extend(items)
    if lang == "en":
        english = refs
    else:
        spanish = refs
for s in english.keys() & spanish.keys():
    name = s.split(".")[-1]
    e, assertion = get_ref(english[s], name)
    z, spanish_assert = get_ref(spanish[s], name)
    proof = "La implementación se ejecutó desde el bloque de la guía verificado en ambos idiomas."
    if assertion:
        proof += " Aserción del ejemplo: " + assertion[:250] + "."
    assembled[s] = ["aserciones de la guía ejecutadas en EN/ES", proof, e, z]
for p in ("config-results.json", "extra-results.json", "app-results.json"):
    for k, v in json.loads((TMP / p).read_text("utf8")).items():
        assert k not in assembled
        assembled[k] = v


def linefind(slug, token):
    for i, l in enumerate(lines(slug)):
        if token in l:
            return f"{slug}:{i + 1}"
    raise ValueError((slug, token))


def canon(value):
    if isinstance(value, tuple):
        return list(value)
    return value


assert set(assembled) == chosen, (len(assembled), len(chosen), chosen - set(assembled))
for sy, v in assembled.items():
    if ".http_client.entities.profile.HttpClientProfile" in sy:
        v[2] = linefind(
            "en/http-client/configuration",
            "`HttpClientProfile` requires only `base_url`",
        )
        v[3] = next(
            f"es/http-client/configuration:{i + 1}"
            for i, l in enumerate(lines("es/http-client/configuration"))
            if "`HttpClientProfile`" in l and "`pool_timeout`" in l
        )
        v[1] = v[1].replace(
            "HttpClientProfile().",
            "HttpClientProfile(base_url='https://inventory.example.invalid').",
        )
        if sy.endswith("base_url"):
            v[1] = (
                "Se verificó que omitir base_url levanta TypeError. El valor explícito https://inventory.example.invalid se conservó al construir el perfil."
            )
        if not sy.endswith("Profile") and not sy.endswith("base_url"):
            v[1] += (
                " Se distingue el valor opcional del perfil de la política global que hereda al omitirlo."
            )
    if sy.endswith("entities.app.App.key"):
        for i, lang in ((2, "en"), (3, "es")):
            v[i] = linefind(lang + "/application/configuration", "| `key`")
    if sy.endswith("SQLite.url"):
        v[1] += (
            " El campo de entrada admite None: la instancia deriva sqlite:///database/database.sqlite del fichero configurado, como explican las dos páginas."
        )
# Pin the owner in cases where a translated section heading or a common field name competes with an unrelated class.
explicit = {
    "orionis.container.container.Container": (
        "application/container/bindings-and-invocation",
        "IContainer",
    ),
    "orionis.environment.facade.Env": ("environment/operations-and-reference", "IEnv"),
    "Application.compiled": ("application/api", "| `compiled: bool`"),
    "Application.withRouting": ("application/bootstrap", "withRouting("),
    "Application.withExceptionHandler": (
        "application/bootstrap",
        "withExceptionHandler(",
    ),
    "entities.app.App.fallback_locale": (
        "application/configuration",
        "| `fallback_locale`",
    ),
    "entities.app.App.language_path": (
        "application/configuration",
        "| `language_path`",
    ),
    "entities.app.App.locale": ("application/configuration", "| `locale`"),
    "entities.identity.Identity": (
        "authentication/configuration-and-guards",
        "Identity(",
    ),
    "entities.tokens.Tokens": ("authentication/configuration-and-guards", "Tokens("),
    "entitites.public.Public": ("storage/configuration", "Public("),
    "entities.hashing.Hashing": ("cryptography/hashing/password-storage", "Hashing("),
    "entities.hashing.Hashing.argon2": (
        "cryptography/hashing/password-storage",
        "Argon2(",
    ),
    "entitites.body.HTTPBodyLimits": ("http/requests", "HTTPBodyLimits"),
    "entities.stack.Stack": ("logging/configuration", "`Stack`"),
    "entities.queue.Queue.failed": ("queues/configuration", "`failed`"),
    "entities.queue.Queue.worker": ("queues/configuration", "`worker`"),
    "entities.scheduler.Scheduler.stores": (
        "console/scheduler-configuration",
        "scheduler.stores",
    ),
    "entities.session.Session": (
        "sessions/configuration-and-security",
        "config/session.py",
    ),
    "entities.testing.Testing": ("testing/results-and-reference", "config/testing.py"),
    "entities.view.View": ("views/configuration-and-cache", "`View`"),
    "enums.lifespan.Lifespan": ("application/lifecycle", "Lifespan.STARTUP"),
    "abstract.reflection.ReflectionAbstract": (
        "utilities/introspection/abstract-classes",
        "ReflectionAbstract(",
    ),
    "modules.inspector.ModuleInspector": (
        "utilities/introspection/module-discovery",
        "ModuleInspector.",
    ),
    "config.options.CorePathName": (
        "application/paths-and-caching",
        "`app_console_commands`",
    ),
    "config.options.PathOverride": (
        "application/paths-and-caching",
        "`withConfigPaths()`",
    ),
}
for k, v in assembled.items():
    matches = [item for suffix, item in explicit.items() if k.endswith(suffix)]
    if ".config.http.entitites.redis.Redis" in k:
        matches = [("http/middleware", "`rate_limit_redis`")]
    if matches:
        slug, token = matches[0]
        for i, lang in ((2, "en"), (3, "es")):
            content = lines(lang + "/" + slug)
            found = next(
                (j for j, l in enumerate(content, 1) if j > 6 and token in l), None
            )
            if not found:
                print("MISSING OWNER", k, lang, slug, token)
                raise ValueError(k)
            v[i] = lang + "/" + slug + ":" + str(found)
    assert v[2][3:].split(":")[0] == v[3][3:].split(":")[0], (k, v[2], v[3])
    assert all(int(x.rsplit(":", 1)[1]) > 6 for x in v[2:])

for sy, v in assembled.items():
    if v[0] != "campo construido y valor serializado":
        continue
    actual = (
        v[1].partition("coinciden en ")[2].partition(". El ")[0].partition(". Se ")[0]
    )
    try:
        actual = ast.literal_eval(actual)
    except (ValueError, SyntaxError):
        continue
    matches = []
    for r in v[2:]:
        slug, n = r.rsplit(":", 1)
        ls = lines(slug)
        idx = int(n) - 1
        l = ls[idx]
        if not l.startswith("|"):
            continue
        top = idx
        while top > 0 and ls[top - 1].startswith("|"):
            top -= 1
        header = [h.strip() for h in re.split(r"(?<!\\)\|", ls[top].strip("| "))]
        cols = re.split(r"(?<!\\)\|", l.strip("| "))
        ind = next(
            (
                i
                for i, cell in enumerate(header)
                if re.fullmatch(
                    r"(?:default(?: value)?|fallback|(?:valor )?(?:predeterminado|por defecto))",
                    cell,
                    re.I,
                )
            ),
            None,
        )
        if ind is None or ind >= len(cols):
            continue
        text = cols[ind].strip().strip("`").strip()
        try:
            value = ast.literal_eval(text)
        except (ValueError, SyntaxError):
            continue
        if canon(actual) == canon(value):
            matches.append(text)
    if len(matches) == 2:
        v[0] = "default de la tabla bilingüe verificado en ejecución"
        v[1] += (
            " Se comparó también el valor literal de la columna de defaults en EN y ES."
        )

dest = Path(os.environ["ORIONIS_DOCS_PROBE_OUTPUT"])
temporary_output = None
try:
    with NamedTemporaryFile(
        mode="w", encoding="utf8", newline="", dir=dest.parent, delete=False
    ) as handle:
        temporary_output = Path(handle.name)
        wr = csv.writer(handle, delimiter="\t", lineterminator="\n")
        wr.writerow(("símbolo", "nivel", "evidencia", "en", "es"))
        for k, data in sorted(assembled.items()):
            for ref in data[2:]:
                slug, no = ref.rsplit(":", 1)
                n = int(no)
                assert 1 <= n <= len(lines(slug)) and lines(slug)[n - 1].strip(), (
                    k,
                    ref,
                )
            wr.writerow((k, *data))
    os.replace(temporary_output, dest)
finally:
    if temporary_output is not None:
        temporary_output.unlink(missing_ok=True)
print(len(assembled), collections.Counter(v[0] for v in assembled.values()))
