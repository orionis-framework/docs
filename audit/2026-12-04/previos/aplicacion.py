"""Dispatch the actual localized test files and HTTP examples through Orionis 1.10.3."""

import ast
import asyncio
from collections import defaultdict
from contextlib import asynccontextmanager
import json
from pathlib import Path
import sys

import httpx
from lote import page_blocks

ORIGIN = "https://catalog.example.com"


async def requests(app, locale):
    from orionis.support.facades import Http

    product = {"id": 42, "name": "Notebook"}
    listing = [product]
    original = {"sku": "NB-42", "name": "Notebook", "stock": 8}
    replacement = dict(original, name="Large notebook", stock=12)
    etag = '"product-42"'
    allow = "GET, HEAD, OPTIONS"
    by_number = {
        1: [("GET", "/products?page=2", None, 200, {"data": listing}, {}, listing)],
        2: [("POST", "/products", original, 201, {"data": {"id": 42}}, {}, 42)],
        3: [
            (
                "PUT",
                "/products/42",
                replacement,
                200,
                {"data": replacement},
                {},
                "Large notebook",
            )
        ],
        4: [
            ("PATCH", "/products/42", {"stock": 5}, 200, {"data": {"stock": 5}}, {}, 5)
        ],
        5: [("DELETE", "/products/42", None, 204, b"", {}, 204)],
        6: [("HEAD", "/products/42", None, 200, b"", {"ETag": etag}, etag)],
        7: [("OPTIONS", "/products/42", None, 204, b"", {"Allow": allow}, allow)],
        8: [
            (
                "QUERY",
                "/products?page=2",
                {"available": True},
                200,
                {"data": listing},
                {},
                listing,
            )
        ],
        9: [
            ("GET", "/products/42", None, 200, {"data": product}, {}, "Notebook"),
            ("HEAD", "/products/42", None, 200, b"", {"ETag": etag}, etag),
        ],
    }
    rows = []
    for b in page_blocks(locale + "/http-client/requests"):
        ns = {}
        exec(compile(b.code, f"{b.page}:{b.line}", "exec"), ns)
        name = next(
            n.name
            for n in ast.parse(b.code).body
            if isinstance(n, ast.AsyncFunctionDef)
        )
        observations = []
        for idx, (verb, path, payload, status, body, headers, want) in enumerate(
            by_number[b.ordinal]
        ):
            with_fixture = Http.response(body, status=status, headers=headers)
            async with Http.fake({(verb, ORIGIN + path): with_fixture}) as fake:
                result = (
                    await ns[name](bool(idx)) if b.ordinal == 9 else await ns[name]()
                )
                assert result == want, (name, result, want)

                def wire(req):
                    header = {k.lower(): v for k, v in req.headers}
                    observed = json.loads(req.body) if req.body else None
                    return (
                        req.client == "catalog"
                        and req.method == verb
                        and req.url == ORIGIN + path
                        and observed == payload
                        and (
                            verb != "PATCH"
                            or header.get("content-type")
                            == "application/merge-patch+json"
                        )
                    )

                fake.assertSentCount(1)
                fake.assertSent(wire)
            facts = f"{verb} {path}, HTTP {status}, retorno {json.dumps(want, ensure_ascii=False)}"
            if payload is not None:
                facts += ", JSON enviado " + json.dumps(payload, ensure_ascii=False)
            if verb == "PATCH":
                facts += ", Content-Type application/merge-patch+json"
            observations.append(facts)
        rows.append(
            b.result(
                "ejecutado", name + "() con Http.fake: " + " | ".join(observations)
            )
        )
    return rows


def module_file(path, code):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    for parent in path.parents:
        if parent == Path("."):
            break
        (parent / "__init__.py").touch()
    path.write_text(code, encoding="utf-8")


def stage_blank(locale):
    slug = lambda page: page_blocks(locale + "/" + page)
    files = {}
    for page in (
        "cases-and-decorators",
        "dependency-injection",
        "writing-and-running-tests",
    ):
        for b in slug("testing/" + page):
            unit = page == "writing-and-running-tests" and b.ordinal == 2
            name = f"tests/guide/test_{page.replace('-', '_')}_{b.ordinal}.py"
            file = "tests/unit/test_price.py" if unit else name
            module_file(file, b.code)
            files[b] = file
    config, engine, facade = slug("testing/results-and-reference")
    module_file("config/testing.py", config.code)
    controller, route, test = slug("getting-started/quick-start")
    module_file("app/http/controllers/greeting_controller.py", controller.code)
    module_file("routes/web.py", route.code)
    test_file = "tests/guide/test_greeting.py"
    module_file(test_file, test.code)
    files[test] = test_file
    return files, (config, engine, facade), (controller, route)


@asynccontextmanager
async def http_lifespan(app):
    incoming, outgoing = asyncio.Queue(), asyncio.Queue()
    task = asyncio.create_task(
        app(
            {"type": "lifespan", "asgi": {"version": "3.0"}}, incoming.get, outgoing.put
        )
    )
    try:
        await incoming.put({"type": "lifespan.startup"})
        assert (await asyncio.wait_for(outgoing.get(), 25))[
            "type"
        ] == "lifespan.startup.complete"
        yield
        await incoming.put({"type": "lifespan.shutdown"})
        assert (await asyncio.wait_for(outgoing.get(), 25))[
            "type"
        ] == "lifespan.shutdown.complete"
    finally:
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)


async def blank(locale):
    from orionis.test.contracts.engine import ITestingEngine

    files, configs, greeting = stage_blank(locale)
    from bootstrap.app import app

    await app.boot()
    results = []
    try:
        engine = await app.make(ITestingEngine)
        engine.setStartDir("tests/guide").setFilePattern("test_*.py").setMethodPattern(
            "test*"
        )
        engine.setVerbosity(0).setFailFast(fail_fast=False).withoutPanel()
        per_module = defaultdict(dict)
        for result in await engine.run():
            per_module[Path(result.file_path).stem][result.method] = result.status.value
        for block, filename in files.items():
            if filename.startswith("tests/unit"):
                continue
            observed = per_module[Path(filename).stem]
            names = {
                m.name
                for c in ast.parse(block.code).body
                if isinstance(c, ast.ClassDef)
                for m in c.body
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
                and m.name.startswith("test")
            }
            assert names and set(observed) == names, (filename, names, per_module)
            skipped = {
                "testExternalFixture",
                "testKnownDefect",
                "testExample",
                "testUnixPath" if sys.platform == "win32" else "testWindowsPath",
            }
            for name, state in observed.items():
                assert state == ("SKIPPED" if name in skipped else "PASSED"), (
                    name,
                    state,
                )
            trace = "; ".join(f"{k} {v}" for k, v in sorted(observed.items()))
            state = "declaración" if names == {"testExample"} else "ejecutado"
            results.append(
                block.result(
                    state,
                    "TestingEngine descubrió " + filename + " y registró " + trace,
                )
            )
        config, contract, facade = configs
        assert (
            app.config("testing.start_dir") == "tests/unit"
            and app.config("testing.method_pattern") == "test*"
        )
        assert (
            app.config("testing.cache_results") is True
            and app.config("testing.fail_fast") is True
        )
        results.append(
            config.result(
                "declaración",
                "BootstrapTesting cargada por Blank: start_dir=tests/unit, method_pattern=test*, cache_results=True y fail_fast=True.",
            )
        )
        for block in (contract, facade):
            ns = {}
            exec(compile(block.code, f"{block.page}:{block.line}", "exec"), ns)
            expected = (
                ["testTotal"]
                if block == contract
                else ["testRejectsNegative", "testTotal"]
            )
            tested = (
                await ns["run_selected_tests"](app)
                if block == contract
                else await ns["run_unit_suite"]()
            )
            assert sorted((r.method, r.status.value) for r in tested) == [
                (n, "PASSED") for n in expected
            ]
            results.append(
                block.result(
                    "ejecutado",
                    "Motor real sobre tests/unit/test_price.py: "
                    + ", ".join(n + " PASSED" for n in expected),
                )
            )
        price = next(b for b, f in files.items() if f.startswith("tests/unit"))
        results.append(
            price.result(
                "ejecutado",
                "TestPrice: testTotal comprobó final_price(1000)==1200 y testRejectsNegative confirmó ValueError para -1; ambos PASSED.",
            )
        )
        async with http_lifespan(app):
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://localhost"
            ) as client:
                response = await client.get("/greeting")
            expected = {"message": "Hello", "app": app.config("app.name")}
            assert response.status_code == 200 and response.json() == expected
        controller, route = greeting
        results.extend(
            [
                controller.result(
                    "ejecutado",
                    "GreetingController.show resolvió IApplication al atender GET /greeting: 200, "
                    + json.dumps(expected),
                ),
                route.result(
                    "ejecutado",
                    "Blank cargó routes/web.py y despachó GET /greeting al método show; estado 200 y JSON válido.",
                ),
            ]
        )
    finally:
        await app.aclose()
    return results
