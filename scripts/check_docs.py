# /// script
# requires-python = ">=3.14"
# dependencies = ["orionis==1.24.0"]
# ///
"""
Check bilingual guides against an isolated Orionis installation and the built site.
"""

import ast
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from html.parser import HTMLParser
from importlib import import_module
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from textwrap import dedent
from urllib.parse import unquote, urljoin, urlsplit

import orionis
from check_examples import FENCES, coverage, public_api
from orionis.foundation import config as core_config
from orionis.foundation.core_config import get_core_config_mapping

ROOT = Path(__file__).resolve().parents[1]
GUIDES = ROOT / "src/content/docs"
SITE = ROOT / "dist"
ORIGIN = "https://docs.orionis-framework.com"


def command_names() -> set[str]:
    """
    Read native signatures from the noninteractive launcher in a temporary project.
    """
    with TemporaryDirectory() as directory:
        bootstrap = Path(directory) / "bootstrap"
        bootstrap.mkdir()
        (bootstrap / "app.py").write_text(
            "from pathlib import Path\nfrom orionis import Application\n"
            "app = Application(base_path=Path.cwd()).create()\n",
            encoding="utf-8",
        )
        result = subprocess.run(
            [sys.executable, "-B", "-m", "orionis.console.cli", "reactor", "--plain"],
            cwd=directory,
            check=True,
            timeout=90,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            encoding="utf-8",
        )
    names = set(re.findall(r"^[ \t]*\d+[ \t]+([\w:-]+)", result.stdout, re.MULTILINE))
    if not names:
        raise ValueError("No native commands found in the Reactor listing")
    return names


def check_imports(source: str, location: str) -> None:
    """
    Resolve Orionis symbols without running code from the guides.
    """
    for node in ast.walk(ast.parse(dedent(source), filename=location)):
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        for alias in node.names:
            module = node.module if isinstance(node, ast.ImportFrom) else alias.name
            if not module or module.split(".")[0] != "orionis":
                continue
            try:
                package = import_module(module)
                if (
                    isinstance(node, ast.ImportFrom)
                    and alias.name != "*"
                    and not hasattr(package, alias.name)
                ):
                    import_module(f"{module}.{alias.name}")
            except ImportError as error:
                raise ImportError(f"{location} +{node.lineno - 1}: {error}") from error


def compare(label: str, expected: set[str], found: set[str]) -> None:
    """
    Report missing and unexpected values for a published inventory.
    """
    if expected != found:
        raise ValueError(
            f"{label}: missing {sorted(expected - found)}, "
            f"unexpected {sorted(found - expected)}"
        )


def configuration_variables() -> set[str]:
    """
    Collect literal environment keys from the installed configuration entities.
    """
    keys = set()
    for path in Path(core_config.__file__).parent.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (
                isinstance(node, ast.Call)
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
                and re.fullmatch(r"[A-Z][A-Z0-9_]{2,}", node.args[0].value)
                and ast.unparse(node.func)
                in {"Env.get", "env", "getenv", "os.getenv", "os.environ.get"}
            ):
                keys.add(node.args[0].value)
    return keys


def check_editorial(path: Path, text: str, title: str) -> None:
    """Keep the public guides independent of historical release pins."""
    header = text.split("---", 2)[1]
    actual = re.search(r"^title: (.+)$", header, re.MULTILINE)
    if not actual or actual[1].strip("'\u0022") != title:
        raise ValueError(f"{path}: title must match {title!r} in the menu")
    if not re.search(r"^description: \S", header, re.MULTILINE):
        raise ValueError(f"{path}: missing description")
    if re.search(
        r"(?i)\b(?:Orionis[ *`v]+|(?:available since|introduced in|"
        r"disponible desde|a partir de) (?:la )?(?:versi[oó]n )?v?)\d+\.\d+\.\d+",
        text,
    ):
        raise ValueError(f"{path}: describe the current API without release history")
    for number, line in enumerate(text.splitlines(), 1):
        if "\t" in line or (line.endswith(" ") and not line.endswith("  ")):
            raise ValueError(f"{path}:{number}: use spaces and remove stray whitespace")
        for match in re.finditer(
            r"(?:^|\x60)\s*(npm (?:install|i|add)|npx) ([^\x60;&|#]+)", line
        ):
            words = match[2].split()
            if match[1] == "npx":
                packages = [
                    word.removeprefix("--package=")
                    for word in words
                    if word.startswith("--package=")
                ]
                if not packages:
                    packages = [word for word in words if not word.startswith("-")][:1]
            else:
                packages = [word for word in words if not word.startswith("-")]
            for package in packages:
                if not re.fullmatch(
                    r"(?:@[\w.-]+/)?[\w.-]+@latest", package.strip("'\u0022")
                ):
                    raise ValueError(f"{path}:{number}: request {package} with @latest")


def check_guides(
    locale: str, commands: set[str], keys: set[str], api: tuple[set[str], set[str]]
) -> dict[str, tuple[Counter[str], set[str]]]:
    """
    Verify catalog coverage, translated routes and Python examples for one locale.
    """
    menu = json.loads((ROOT / "config/documentation-menu.json").read_text("utf-8"))
    titles = {
        p["slug"][locale]: p["title"][locale]
        for p in menu["pages"]
        if p["kind"] == "doc"
    }
    paths = {
        file.relative_to(GUIDES / locale).with_suffix("").as_posix(): file
        for file in (GUIDES / locale).rglob("*.md")
    }
    compare(locale, set(titles), {f"/{locale}/{key}" for key in paths})
    catalog = paths["console/built-in-commands"].read_text("utf-8")
    names = re.findall(r"^\| \[`([\w:-]+)`\]", catalog, re.MULTILINE)
    compare(f"{locale} commands", commands, set(names))
    if len(names) != len(set(names)):
        raise ValueError(f"{locale}: repeated command in the catalog")
    config = paths["application/configuration"].read_text("utf-8")
    table = config.split('id="configuration-sections"', 1)[1].split(
        'id="configuration-container"', 1
    )[0]
    sections = set(re.findall(r"^\| `(\w+)` \| `\w+` \|", table, re.MULTILINE))
    compare(f"{locale} sections", set(get_core_config_mapping()), sections)
    missing_keys = keys.copy()
    inventory = {}
    documented = Counter()
    missing_examples = []
    for name, path in paths.items():
        text = path.read_text("utf-8")
        check_editorial(path, text, titles[f"/{locale}/{name}"])
        missing_keys.difference_update(re.findall(r"\b[A-Z][A-Z0-9_]{2,}\b", text))
        languages = Counter()
        for match in FENCES.finditer(text):
            language = (match[3].strip() or "text").split()[0]
            languages[language] += 1
            if language in {"python", "py"}:
                line = text.count("\n", 0, match.start()) + 2
                check_imports(match[4], f"{locale}/{name}.md:{line}")
        names, errors = coverage(text, *api, name)
        inventory[name] = (languages, names)
        documented.update(names)
        for line, heading, missing in errors:
            missing_examples.append(
                f"{locale}/{name}.md:{line} ({heading}): {', '.join(missing)}"
            )
    if missing_examples:
        raise ValueError("Missing API examples:\n" + "\n".join(missing_examples))
    print(
        f"{locale}: {len(paths)} guides, {sum(x['python'] for x, _ in inventory.values())} Python blocks, "
        f"{documented.total()} API names counted per page with examples"
    )
    if missing_keys:
        raise ValueError(
            f"{locale}: undocumented configuration variables {sorted(missing_keys)}"
        )
    return inventory


class Page(HTMLParser):
    """
    Collect internal references and detect ambiguous fragment destinations.
    """

    def __init__(self, path: str) -> None:
        """
        Initialize the document URL, identifiers and links.
        """
        super().__init__()
        self.path = path
        self.ids = set()
        self.links = set()
        self.alternates = {}
        self.canonical = None
        self.lang = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """
        Record actual HTML attributes, ignoring escaped examples and script text.
        """
        values = dict(attrs)
        if identifier := values.get("id"):
            if identifier in self.ids:
                raise ValueError(f"{self.path}: duplicate id {identifier}")
            self.ids.add(identifier)
        if tag == "html":
            self.lang = values.get("lang")
        if tag == "link" and values.get("rel") == "canonical":
            self.canonical = values.get("href")
            # The error document lives at /404.html but has a synthetic /404 canonical.
            return
        if tag == "link" and (language := values.get("hreflang")):
            self.alternates[language] = values.get("href")
        if tag in {"a", "link", "img", "script", "source"}:
            if href := values.get("href") or values.get("src"):
                self.links.add(href)


def check_site(routes: set[str]) -> None:
    """
    Require emitted pages and validate internal links and fragments after Astro builds.
    """
    sitemap = {
        node.text
        for file in SITE.glob("sitemap-*.xml")
        if file.name != "sitemap-index.xml"
        for node in ET.parse(file).iterfind(".//{*}loc")
    }
    compare("Sitemap", {ORIGIN + route for route in routes}, sitemap)
    pages = {}
    targets = {}
    for file in SITE.rglob("*.html"):
        path = "/" + file.relative_to(SITE).as_posix().removesuffix("index.html")
        page = Page(path)
        page.feed(file.read_text("utf-8"))
        page.close()
        route = path.rstrip("/") or "/"
        pages[route] = page.ids
        if route in routes:
            locale, slug = route[1:].split("/", 1)
            translations = {
                language: f"{ORIGIN}/{language}/{slug}" for language in ("en", "es")
            }
            translations["x-default"] = translations["en"]
            if (
                page.lang != locale
                or page.canonical != ORIGIN + route
                or page.alternates != translations
            ):
                raise ValueError(
                    f"{route}: invalid language, canonical URL or alternates"
                )
        for href in page.links:
            url = urlsplit(urljoin(ORIGIN + path, href))
            if url.hostname != "docs.orionis-framework.com":
                continue
            target = unquote(url.path).removesuffix("/index.html").rstrip("/") or "/"
            targets.setdefault((target, unquote(url.fragment)), path)
    missing = routes - pages.keys()
    if missing:
        raise ValueError(f"Missing compiled pages: {sorted(missing)}")
    for (path, fragment), source in targets.items():
        if path not in pages:
            if not (SITE / path.lstrip("/")).is_file():
                raise ValueError(f"{source} links to missing page {path}")
        elif fragment and fragment not in pages[path]:
            raise ValueError(f"{source} links to missing fragment {path}#{fragment}")
    print(f"{len(pages)} HTML files, {len(targets)} distinct internal destinations")


def main() -> None:
    """
    Compare both locales with the installed release and check the generated HTML.
    """
    commands = command_names()
    print(f"Orionis {version('orionis')}: {len(commands)} native commands")
    keys = configuration_variables()
    print(f"{len(keys)} environment keys in configuration entities")
    api = public_api(Path(orionis.__file__).parent)
    en = check_guides("en", commands, keys, api)
    es = check_guides("es", commands, keys, api)
    compare("Translated pages", set(en), set(es))
    for name, (counts, names) in en.items():
        es_counts, es_names = es[name]
        compare(f"{name}: API examples", names, es_names)
        if es_counts != counts:
            raise ValueError(
                f"{name}: different code blocks, en={counts}, es={es_counts}"
            )
    if "--guides-only" not in sys.argv:
        menu = json.loads((ROOT / "config/documentation-menu.json").read_text("utf-8"))
        check_site({slug for page in menu["pages"] for slug in page["slug"].values()})


if __name__ == "__main__":
    main()
