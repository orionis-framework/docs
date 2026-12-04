"""Check the application-level distinctions added in this review on Orionis 1.10.3.

Run from the documentation worktree using the release interpreter:
python -X utf8 -B audit/2026-12-04/build/comprobar_limites.py <unpacked core>
"""

import asyncio
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory


async def check(core):
    sys.path.insert(0, str(core))
    sys.path.insert(0, str(Path.cwd()))
    import httpx
    import orionis
    from jinja2 import TemplateNotFound
    from orionis import Application
    from orionis.http.client.response import ClientResponse
    from orionis.localization import TranslationLoader, TranslationRepository, Translator
    from orionis.metadata import VERSION
    from orionis.schemas import Schema, constraints
    from orionis.schemas.validator import Schema as Validator
    from orionis.support.facades import Crypt, View
    from orionis.view.exceptions import ViewRenderException, ViewTemplateNotFoundException

    assert VERSION == "1.10.3" and Path(orionis.__file__).resolve().is_relative_to(core)
    pages = Path(__file__).resolve().parents[3] / "src/content/docs"
    for locale in ("en", "es"):
        reference = (pages / locale / "validation/constraints-and-reference.md").read_text("utf-8")
        controllers = set(re.findall(r"^class (\w+)Controller\(BaseController\):", reference, re.M))
        assert controllers == set(constraints.__all__), controllers.symmetric_difference(constraints.__all__)

    class Contact(Schema, rename="camel"):
        display_name: str

    contact = await Validator.validate({"displayName": "Ada"}, Contact)
    assert contact.toDict() == {"display_name": "Ada"}
    # Construct a completed response to exercise decoding only.
    result = ClientResponse(200, (), b'{"build.id": 7, "build": {"id": 8}, "": null}')
    assert result.json() == result.json(None)
    assert result.json()["build.id"] == 7 and result.json("build.id") == 8
    assert result.json("") is None

    root = Path.cwd()
    language = root / "resources/lang"
    language.mkdir(parents=True)
    (language / "en.json").write_text('{"contact": ":name (:name_full)"}', encoding="utf-8")
    loader = TranslationLoader(language)
    translator = Translator(locale="en", fallback="en", loader=loader, repository=TranslationRepository(loader))
    assert translator.get("contact", name=":name_full", name_full="Ada") == ":name_full (Ada)"

    templates = root / "resources/views"
    templates.mkdir(parents=True)
    (templates / "partial.html").write_text('{% include "missing.html" %}', encoding="utf-8")
    (templates / "parent.html").write_text('{% extends "missing.html" %}', encoding="utf-8")
    routes = root / "routes"
    routes.mkdir()
    (routes / "__init__.py").touch()
    registrations = []
    for locale in ("en", "es"):
        request_page = (pages / locale / "http/requests.md").read_text("utf-8")
        handlers = re.findall(r"^```python\n(.*?)^```[ \t]*$", request_page, re.M | re.S)
        handler, = (block for block in handlers if "async def inspect_request(" in block)
        # Register each translation on a distinct path in the same fixture.
        registrations.append(handler.replace("/request-info/", f"/{locale}/request-info/")
                             .replace("inspect_request", f"inspect_request_{locale}"))
    (routes / "api.py").write_text("\n".join(registrations), encoding="utf-8")
    app = Application(base_path=root)
    app.withConfigApp(key=secrets.token_bytes(32), cipher="AES-256-GCM")
    app.withRouting(api="routes/api.py")
    app.create()
    await app.boot()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as client:
        for locale in ("en", "es"):
            path = f"/{locale}/request-info/42"
            filled = await client.get(path + "?tag=python&tag=&page=")
            omitted = await client.get(path)
            assert filled.status_code == omitted.status_code == 200
            assert filled.json()["tags"] == ["python", ""] and filled.json()["page"] == ""
            assert omitted.json()["page"] == "1"
    assert Crypt.decrypt(Crypt.encrypt("  ")) == "  "
    try:
        Crypt.encrypt("")
    except ValueError:
        pass
    else:
        raise AssertionError("Expected empty plaintext to be rejected")
    for template, expected in (("missing", ViewTemplateNotFoundException),
                               ("partial", ViewRenderException), ("parent", ViewRenderException)):
        try:
            await View.make(template)
        except expected as exc:
            assert isinstance(exc.__cause__, TemplateNotFound)
        else:
            raise AssertionError(f"{template} should raise {expected.__name__}")
    print(VERSION, "imports, rule coverage EN/ES, schema keys, JSON paths, translation and view errors passed")


if __name__ == "__main__":
    source = Path(sys.argv[1]).resolve()
    if len(sys.argv) == 3 and sys.argv[2] == "--fixture":
        asyncio.run(check(source))
    else:
        # Windows closes Orionis log file handles when the child exits.
        with TemporaryDirectory() as project:
            subprocess.run([sys.executable, "-X", "utf8", "-B", os.path.abspath(__file__),
                            str(source), "--fixture"], cwd=project, check=True)

