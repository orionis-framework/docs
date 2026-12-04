"""Check the published menu or cross-reference the locally rendered bilingual manual."""
import argparse
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import urlopen
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
SITE = "https://docs.orionis-framework.com"
CATALOG = json.loads((ROOT / "config/documentation-menu.json").read_bytes())
NAV = json.loads((ROOT / "config/documentation-navigation.json").read_bytes())


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids = set()
        self.main_ids = set()
        self.duplicate_anchors = set()
        self.in_main = False
        self.links = set()
        self.nav = []
        self.nav_text = {}
        self.current_link = None
        self.in_title = False
        self.title = []
        self.language = None
        self.options = []
        self.in_selector = False
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "h1":
            self.in_title = True
        if tag == "main":
            self.in_main = True
        if "id" in a:
            self.ids.add(a["id"])
            if self.in_main:
                if a["id"] in self.main_ids:
                    self.duplicate_anchors.add(a["id"])
                self.main_ids.add(a["id"])
        if tag == "html":
            self.language = a.get("lang")
        if tag == "orionis-language-select":
            self.in_selector = True
        if self.in_selector and tag == "option":
            self.options.append((a["value"], "selected" in a))
        if tag == "a" and (href := a.get("href")):
            self.links.add(href)
            if "data-page-id" in a:
                self.current_link = a["data-page-id"]
                self.nav_text[self.current_link] = []
                self.nav.append((a["data-page-id"], a.get("data-nav-group"),
                                 a.get("data-nav-subgroup"), href.rstrip("/")))

    def handle_data(self, data):
        if self.current_link is not None:
            self.nav_text[self.current_link].append(data)
        if self.in_title:
            self.title.append(data)

    def handle_endtag(self, tag):
        if tag == "h1":
            self.in_title = False
        if tag == "a":
            self.current_link = None
        if tag == "main":
            self.in_main = False
        if tag == "orionis-language-select":
            self.in_selector = False


def check(published, root):
    catalog = CATALOG["pages"]
    by_id = {p["id"]: p for p in catalog}
    assert len(by_id) == len(catalog), "Duplicate page ID"
    docs = root / "dist"
    pages = {}
    targets = set()
    errors = []
    for lang in CATALOG["locales"]:
        expected_menu = []
        for section in NAV["sections"]:
            groups = section.get("groups", [{"id": None, "pageIds": section["pageIds"]}])
            assert [i for group in groups for i in group["pageIds"]] == section["pageIds"]
            for group in groups:
                for pid in group["pageIds"]:
                    expected_menu.append((pid, section["id"], group["id"], by_id[pid]["slug"][lang]))
        assert [item[0] for item in expected_menu] == list(by_id)
        slugs = []
        for p in catalog:
            slug = p["slug"][lang]
            slugs.append(slug)
            if published and slug != "/" + lang + "/getting-started":
                continue
            source = root / ({"doc": "src/content/docs", "astro": "src/pages"}[p["kind"]]) / slug.lstrip("/")
            source = source.with_suffix("." + {"doc": "md", "astro": "astro"}[p["kind"]])
            if not source.is_file():
                errors.append(f"Missing {source}")
            if published:
                with urlopen(SITE + slug + "/", timeout=30) as response:
                    html = response.read().decode()
            else:
                html = (docs / slug.lstrip("/") / "index.html").read_text("utf-8")
            page = Page(html)
            pages[slug] = page
            if not published:
                errors.extend(f"{slug}: duplicate article anchor {anchor}" for anchor in sorted(page.duplicate_anchors))
            if page.nav != expected_menu:
                errors.append(f"{slug}: sidebar ID, section, group, order or URL differs")
            if " ".join("".join(page.title).split()) != p["title"][lang]:
                errors.append(f"{slug}: H1 differs from catalog title")
            for pid, chunks in page.nav_text.items():
                if " ".join("".join(chunks).split()) != by_id[pid].get("label", by_id[pid]["title"])[lang]:
                    errors.append(f"{slug}: visible sidebar label differs for {pid}")
            if page.language != lang:
                errors.append(f"{slug}: html lang {page.language}")
            options = {(p["slug"][loc], loc == lang) for loc in CATALOG["locales"]}
            if set(page.options) != options:
                errors.append(f"{slug}: language selector {page.options}")
            for link in NAV["externalLinks"]:
                if link["url"] not in page.links:
                    errors.append(f"{slug}: missing external link {link['id']}")
        assert len(set(slugs)) == len(slugs), f"Duplicate route: {lang}"
        if not published:
            sources = {"/" + p.relative_to(root / "src/content/docs").with_suffix("").as_posix()
                       for p in (root / "src/content/docs" / lang).rglob("*.md")}
            expected = {p["slug"][lang] for p in catalog if p["kind"] == "doc"}
            if sources != expected:
                errors.append(f"{lang}: Markdown route difference {sources ^ expected}")
    if not published:
        content_dir = root / "src/content/docs"
        markdown = {"/" + p.relative_to(content_dir).with_suffix("").as_posix() for p in content_dir.rglob("*.md")}
        listed = {slug for p in catalog if p["kind"] == "doc" for slug in p["slug"].values()}
        if markdown != listed:
            errors.append(f"Physical and catalog Markdown routes differ: {sorted(markdown ^ listed)}")
        sitemap = []
        index = ElementTree.parse(docs / "sitemap-index.xml")
        for loc in index.findall(".//{*}loc"):
            tree = ElementTree.parse(docs / Path(urlsplit(loc.text).path).name)
            sitemap.extend(node.text for node in tree.findall(".//{*}loc"))
        if sorted(sitemap) != sorted(SITE + slug for slug in pages):
            errors.append("Sitemap differs from the localized page catalog")
        search = json.loads((docs / "pagefind/pagefind-entry.json").read_bytes())["languages"]
        if {k: v["page_count"] for k, v in search.items()} != {k: len(catalog) for k in CATALOG["locales"]}:
            errors.append("Pagefind page counts differ from the catalog")
        for slug, page in pages.items():
            for href in page.links:
                dest = urlsplit(urljoin(SITE + slug, href))
                if dest.netloc != urlsplit(SITE).netloc or dest.scheme not in {"http", "https"}:
                    continue
                path = unquote(dest.path).rstrip("/") or "/"
                fragment = unquote(dest.fragment)
                targets.add((path, fragment))
                if path in pages:
                    if fragment and fragment not in pages[path].ids:
                        errors.append(f"{slug} -> {href}: missing fragment")
                elif not any(p.is_file() for p in [docs / path.lstrip("/"), docs / path.lstrip("/") / "index.html"]):
                    errors.append(f"{slug} -> {href}: missing route or asset")
    print(f"{len(pages)} HTML pages, {len(by_id)} menu entries per locale, "
          f"{len(targets)} distinct local destinations with fragments, {len(errors)} issues")
    for message, count in Counter(errors).items():
        print(f"{count}x {message}")
    return int(bool(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--published", action="store_true", help="Compare the menu from both live landing pages")
    parser.add_argument("--root", type=Path, default=ROOT, help="Build of the same catalog to validate, e.g. a clean baseline")
    args = parser.parse_args()
    raise SystemExit(check(args.published, args.root.resolve()))

