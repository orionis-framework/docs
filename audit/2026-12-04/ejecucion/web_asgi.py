"""Peticiones ASGI a las rutas literales de requests y responses; la aplicación vive en un directorio nuevo."""

import argparse
import ast
import asyncio
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import re
import sys

import httpx
import msgspec
from comun import DOCS, page_blocks, save


def routes_from(block):
    calls = []
    for node in ast.walk(ast.parse(block.code)):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "Route"
        ):
            calls.append(
                (
                    node.func.attr.upper(),
                    re.sub(r"\{\w+:int\}", "7", node.args[0].value),
                )
            )
    return calls


def options(number):
    if number in (1, 2):
        return {"json": {"name": "Ada", "tags": ["demo"]}}
    if number == 3:
        return {"json": [7, 8]}
    if number == 4:
        return {
            "content": b"x=a&x=b",
            "headers": {"Content-Type": "application/x-www-form-urlencoded"},
        }
    if number in (5, 6):
        return {
            "files": {"attachment": ("demo.txt", b"Ada", "text/plain")},
            "data": {"title": "Example"},
        }
    if number == 7:
        return {
            "content": msgspec.msgpack.encode({"name": "Ada"}),
            "headers": {"Content-Type": "application/msgpack"},
        }
    if number == 9:
        return {
            "content": b"<demo><name>Ada</name><item>A</item></demo>",
            "headers": {"Content-Type": "application/xml"},
        }
    if number in (10, 11, 12):
        return {
            "content": b"demo",
            "headers": {
                "Content-Type": "text/plain"
                if number == 10
                else "application/octet-stream"
            },
        }
    if number == 13:
        return {"params": [("tag", "demo"), ("page", 3)]}
    if number == 14:
        return {
            "content": b'{"mode":"demo"}',
            "headers": {"Content-Type": "application/vnd.example+json"},
        }
    return {"json": 7}


def assert_input(number, value):
    if number in (1, 2):
        assert value["name"] == "Ada"
    elif number == 3:
        assert value["value"] == [7, 8]
    elif number == 4:
        assert (
            value["all_values"]["x"] == ["a", "b"] and value["last_values"]["x"] == "b"
        )
    elif number == 5:
        assert (
            value["files"][0]["size"] == 3
            and value["files"][0]["filename"] == "demo.txt"
        )
    elif number == 6:
        assert value["original_name"] == "demo.txt" and len(value["id"]) == 32
    elif number == 7:
        assert value["value"] == {"name": "Ada"}
    elif number == 9:
        assert value == {"root": "demo", "name": "Ada", "items": ["A"]}
    elif number == 10:
        assert value == {"text": "demo", "characters": 4}
    elif number in (11, 12):
        assert value == {"size": 4, "sha256": sha256(b"demo").hexdigest()}
    elif number == 13:
        assert value["item_id"] == 7 and value["tags"] == ["demo"]
    elif number == 14:
        assert value["value"] == {"mode": "demo"}
    elif number == 15:
        assert value["value"] == 7


def write_file(path, body):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(body, "utf-8")
    if path.suffix == ".py":
        for parent in path.parents:
            if parent == Path("."):
                break
            (parent / "__init__.py").touch()


def views(locale):
    modules = {
        "authentication/account-recovery": {
            5: "app/http/controllers/recovery_pages_controller.py",
            6: "routes/recovery.py",
        },
        "localization/application-and-views": {
            3: "app/http/controllers/localized_greeting_controller.py",
            4: "app/http/controllers/localized_report_controller.py",
            5: "routes/locales.py",
        },
        "views/template-language": {
            1: "app/http/controllers/report_page_controller.py",
            2: "routes/reports.py",
        },
        "views/providers-and-extensions": {
            1: "app/views/extensions/support_link.py",
            2: "app/providers/view_helpers_provider.py",
            4: "app/http/controllers/view_helpers_controller.py",
            5: "routes/view_helpers.py",
        },
    }
    for page, targets in modules.items():
        slug = locale + "/" + page
        source = (DOCS / (slug + ".md")).read_text("utf-8")
        for match in re.finditer(
            r"^\x60{3}(?:json|html|jinja2?)\n(.*?)^\x60{3}", source, re.M | re.S
        ):
            intro = source[: match.start()].rsplit("\x60\x60\x60", 1)[-1]
            paths = re.findall(
                r"(resources/(?:views|lang)/[\w./-]+\.(?:json|html))", intro
            )
            if paths:
                write_file(paths[-1], match[1])
        blocks = page_blocks(slug)
        for index, path in targets.items():
            write_file(path, blocks[index - 1].code)
    import orionis

    source = Path(orionis.__file__).resolve().parents[1]
    sys.path.append(str(source))
    write_file("app/models/user.py", (source / "app/models/user.py").read_text("utf-8"))
    write_file(
        "resources/views/layouts/auth.html",
        "<main>{% block auth_heading %}{% endblock %}{% block auth_form %}{% endblock %}</main>",
    )
    return modules


async def exercise(locale, output):
    from orionis import Application

    modules = []
    rows = []
    current = Path.cwd()
    sys.path.insert(0, str(current))
    routes = current / "routes"
    routes.mkdir()
    (routes / "__init__.py").touch()
    for section in ("requests", "responses"):
        for block in page_blocks(locale + "/http/" + section):
            endpoints = routes_from(block)
            if not endpoints:
                continue
            name = f"{section}_{block.ordinal}"
            (routes / (name + ".py")).write_text(block.code, "utf-8")
            modules.append((block, name, endpoints))
    page = (DOCS / locale / "http/responses.md").read_text("utf-8")
    template = re.search(
        r"resources/views/responses/preview\.html.*?^\x60{3}(?:jinja2?|html)\n(.*?)^\x60{3}",
        page,
        re.M | re.S,
    )[1]
    path = current / "resources/views/responses/preview.html"
    path.parent.mkdir(parents=True)
    path.write_text(template, "utf-8")
    view_modules = views(locale)
    app = Application(base_path=current).withRouting(
        api=["routes/" + name + ".py" for block, name, endpoints in modules],
        web=[
            "routes/locales.py",
            "routes/reports.py",
            "routes/view_helpers.py",
            "routes/recovery.py",
        ],
    )
    provider = page_blocks(locale + "/views/providers-and-extensions")[2]
    exec(compile(provider.code, provider.page, "exec"), {"app": app})
    app.create()
    await app.boot()
    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app), base_url="http://localhost"
        ) as client:
            for page, observations in {
                "authentication/account-recovery": [
                    ("/forgot-password", 200, 'name="email"')
                ],
                "localization/application-and-views": [
                    ("/reports/es", 200, "Informes"),
                    ("/reports/en", 200, "Reports"),
                    ("/reports/fr", 404, "Unsupported"),
                    ("/greeting/es", 200, ""),
                    ("/report-summary/es", 200, "Informes"),
                ],
                "views/template-language": [("/reports", 200, "Monthly summary")],
                "views/providers-and-extensions": [("/view-helpers", 200, "1,250.50")],
            }.items():
                outcomes = []
                for path, status, needle in observations:
                    result = await client.get(path)
                    assert result.status_code == status, (
                        page,
                        path,
                        result.status_code,
                        result.text[:120],
                    )
                    assert needle in result.text, (page, needle, result.text[:160])
                    if path == "/reports/es":
                        assert (
                            result.headers["content-language"] == "es"
                            and "Ada" in result.text
                        )
                    if path == "/reports":
                        assert "Usage overview" in result.text
                    if path == "/forgot-password":
                        assert (
                            result.headers["cache-control"] == "no-store"
                            and "csrf" in result.text
                        )
                    if path == "/view-helpers":
                        assert "Notebook" in result.text and "<a " in result.text
                    outcomes.append(f"GET {path} → {status}")
                for ordinal in sorted(
                    set(view_modules[page])
                    | ({3} if page == "views/providers-and-extensions" else set())
                ):
                    block = page_blocks(locale + "/" + page)[ordinal - 1]
                    rows.append(
                        block.result(
                            "ejecutado",
                            "Proyecto temporal con módulos, configuración, rutas y plantillas literales. "
                            + ", ".join(outcomes)
                            + ". Se comprobó el contenido renderizado.",
                        )
                    )
            for block, name, endpoints in modules:
                evidence = []
                try:
                    if name == "responses_13":
                        await import_module("routes." + name).prepare_report()
                    for method, path in endpoints:
                        is_input = name.startswith("requests_")
                        kwargs = options(block.ordinal) if is_input else {}
                        result = await client.request(method, path, **kwargs)
                        allowed = {200, 201, 202, 204, 303}
                        assert result.status_code in allowed, (path, result.status_code)
                        if is_input:
                            assert_input(block.ordinal, result.json())
                        elif path in (
                            "/responses/report",
                            "/responses/report/download",
                        ):
                            assert result.content == b"id,name\n1,Ada\n"
                        elif path == "/responses/export":
                            assert b"7,Notebook" in result.content
                        elif path == "/responses/progress":
                            assert result.content.count(b"event: progress") == 3
                        elif path == "/responses/preferences":
                            assert "theme=dark" in result.headers["set-cookie"]
                        elif path == "/responses/metadata":
                            assert result.headers["x-service"] == "catalog"
                        elif path == "/responses/formatted-product":
                            assert result.json()["code"] == "P-007"
                        elif path == "/responses/product-page":
                            assert "Notebook" in result.text
                        elif result.status_code == 303:
                            assert result.headers["location"].startswith("/")
                        elif result.status_code == 204:
                            assert not result.content
                        else:
                            assert result.content
                        evidence.append(
                            f"{method} {path} → {result.status_code}, {len(result.content)} bytes"
                        )
                    if name == "requests_15":
                        rejected = await client.post(
                            endpoints[0][1],
                            content=b"bad-json",
                            headers={"Content-Type": "application/json"},
                        )
                        assert rejected.status_code == 400
                        evidence.append("JSON mal formado → 400")
                    rows.append(
                        block.result(
                            "ejecutado",
                            "Aplicación ASGI temporal con el módulo literal. "
                            + ", ".join(evidence),
                        )
                    )
                except Exception as exc:
                    rows.append(
                        block.result(
                            "parcial",
                            "Se registró el módulo literal en la aplicación ASGI. "
                            + ", ".join(evidence),
                            "La respuesta requiere revisión: " + repr(exc)[:210],
                        )
                    )
    finally:
        await app.aclose()
    save(output, rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("locale")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    asyncio.run(exercise(args.locale, args.output))
