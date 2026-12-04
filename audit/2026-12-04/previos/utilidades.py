"""Execute each utilities block that had only aggregate evidence, inside its localized example project."""

import argparse
import ast
import asyncio
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import chdir, redirect_stdout, redirect_stderr
import importlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import ModuleType

from lote import DOCS, HERE, bloques, page_blocks, save
from repetir import check_origin

FIXTURES = {
    "instances": "app.services.report_service",
    "modules": "app.plugins.catalog",
}
REFLECTORS = {"abstract-classes", "concrete-classes"}


def make_fixture(root, module, code):
    target = root.joinpath(*module.split(".")).with_suffix(".py")
    target.parent.mkdir(parents=True)
    target.parent.joinpath("__init__.py").touch()
    root.joinpath("app", "__init__.py").touch()
    target.write_text(code, encoding="utf8")
    return target


def invoke_controller(controller, runner):
    from orionis.container.container import Container

    container = Container()
    obj = runner.run(container.make(controller))
    response = runner.run(container.call(obj, "__call__"))
    assert response.getStatusCode() == 200
    return json.loads(response.getBody())


def consume(b, scope, runner):
    """Check effects, sources and controller/fixture bodies that have no inline assertion."""
    page, n = b.page.rsplit("/", 1)[-1], b.ordinal
    if page in REFLECTORS and n == 1:
        abstract = page == "abstract-classes"
        klass = scope["ReportContract" if abstract else "ReportService"]
        assert scope["r"].getClass() is klass
        if abstract:

            class SampleReport(klass):
                def render(self, item_id, mode="brief"):
                    return super().render(item_id, mode)

            instance = SampleReport()
        else:
            instance = klass()
        assert (
            instance.render(7) == "7:brief" and runner.run(instance.fetch()) == "data"
        )
        assert instance.title == "json" and instance.normalize() == "json"
        return f"El reflector devolvió {klass.__name__}. render(7) produjo 7:brief, fetch devolvió data y title y normalize devolvieron json."
    if page in REFLECTORS and n in (67, 72) and "MetadataController" in scope:
        from orionis.container.container import Container

        exported = runner.run(Container().make(scope["ReportExporter"])).actions()
        data = invoke_controller(scope["MetadataController"], runner)
        assert "render" in exported and data == {"actions": exported}
        return "El contenedor construyó ReportExporter e inyectó ReportCatalog en MetadataController. ReportExporter.actions incluyó render y la respuesta HTTP 200 de MetadataController contenía la misma lista."
    if page == "instances":
        if n == 2:
            obj = scope["ReportService"]()
            assert obj.render(8) == "Sales: 8" and runner.run(obj.refresh()) == "Sales"
            assert obj.label == "SALES" and obj.inherited() == "base"
            return "ReportService.render(8) devolvió Sales: 8, refresh devolvió Sales, label fue SALES e inherited devolvió base."
        if n == 5:
            assert scope["reflected"].getInstance() is scope["service"]
            return (
                "ReflectionInstance.getInstance() devolvió la misma instancia service."
            )
        if n == 119:
            data = invoke_controller(scope["DiagnosticsController"], runner)
            assert (
                data["class"] == "app.services.report_service.ReportService"
                and "render" in data["methods"]
            )
            return "El contenedor inyectó ReportService y DiagnosticsController respondió HTTP 200 con la clase app.services.report_service.ReportService y render en methods."
    if page == "modules":
        if n == 2:
            assert scope["CatalogPlugin"]().run() == "catalog"
            assert (
                scope["list_items"]() == ["book"]
                and runner.run(scope["refresh_items"]()) == 1
            )
            assert scope["_prepare"]() and runner.run(scope["_prepare_async"]())
            assert scope["__sign"]() == runner.run(scope["__sign_async"]()) == "signed"
            return "CatalogPlugin.run devolvió catalog, list_items devolvió ['book'], refresh_items devolvió 1 y las funciones privadas y protegidas produjeron signed y True."
        if n in (3, 5):
            assert scope["reflected"].getModule() is importlib.import_module(
                "app.plugins.catalog"
            )
            return "ReflectionModule.getModule() devolvió el módulo importado app.plugins.catalog."
        if n == 41:
            assert runner.run(scope["inspect_and_refresh"]()) == 1
            return "inspect_and_refresh localizó refresh_items entre las funciones async públicas, la esperó y devolvió 1."
        if n == 62:
            data = invoke_controller(scope["PluginController"], runner)
            assert (
                "CatalogPlugin" in data["classes"]
                and "_InternalPlugin" not in data["classes"]
            )
            return "El contenedor inyectó PluginCatalog y PluginController devolvió HTTP 200 con CatalogPlugin en classes y excluyó _InternalPlugin."
    if page in FIXTURES:
        key = "custom:note" if page == "instances" else "custom:catalog"
        if n == (112 if page == "instances" else 55):
            expected = "diagnostic" if page == "instances" else "loaded"
            assert scope["reflected"][key] == expected
            return f"Se leyó {key} en el reflector después de asignarle {expected}."
        if n == (118 if page == "instances" else 61):
            assert (
                key not in scope["reflected"]
                and "custom:missing" not in scope["reflected"]
            )
            return f"del dejó ausentes {key} y custom:missing en el reflector."
    return ""


def assert_examples(b, ns, runner):
    """Also call the example subjects when the inline example only inspects their metadata."""
    page, n = b.page.rsplit("/", 1)[-1], b.ordinal
    if page == "callables":
        if n == 1:
            assert ns["quote"](3) == "3 USD" and ns["Action"]()(7) == 7
        elif n == 2:
            assert ns["label"]("ada") == "ADA" and ns["Catalog"]().update() is None
        elif n == 3:
            assert ns["calculate"](7) == 14
        elif n == 4:
            assert ns["invoice"](ns["TaxService"](), 11.5) == 11.5
        elif n == 5:
            assert ns["run"]() == 1
    elif page == "dependencies-and-discovery":
        if n == 1:
            repo = ns["Repository"]()
            assert ns["handler"](repo, 7) == (repo, 7, 25)
        elif n == 2:
            assert ns["options"](7, "x", 1, tag=True) == (
                7,
                "x",
                (1,),
                5,
                {"tag": True},
            )
        elif n == 5:
            obj = ns["Actions"]()
            assert obj.handle(7) == (7, 10) and obj.byClass() == obj.byStatic() == 1
        elif n == 12:
            assert ns["empty"]() is None and ns["defaults"]() == 25
        elif n == 14:
            assert ns["search"]("book") == ("book", 25)
    elif page == "reflection":
        if n == 1:
            assert ns["handler"](7) == 14
        elif n == 2:
            assert ns["CatalogService"]().total([2, 3]) == 5
        elif n == 3:
            assert ns["action"].run() is None
        elif n == 5:

            async def results():
                return (
                    await ns["fetch"](),
                    [value async for value in ns["events"]()],
                    await ns["Immediate"](),
                )

            assert list(ns["rows"]()) == [1] and runner.run(results()) == (
                1,
                ["ready"],
                1,
            )
        elif n == 6:
            assert ns["work"]() is None
        elif n == 7:
            assert ns["Product"]().price == 5


def run_page(page):
    selected = [b for b in bloques({"utilities"}) if b.page == page]
    guide = page.rsplit("/", 1)[-1]
    rows = []
    with (
        TemporaryDirectory() as directory,
        chdir(directory),
        asyncio.Runner() as runner,
    ):
        root = Path(directory)
        sys.path.insert(0, str(root))
        # A real source file is required by inspect.getsource and pickle.
        sample_file = root / "examples.py"
        example = ModuleType("utility_examples")
        example.__file__ = str(sample_file)
        sys.modules[example.__name__] = example
        scope = example.__dict__
        program = []
        starting = {}
        for b in selected:
            starting[b.ordinal] = len(program)
            program.extend(b.code.splitlines())
            program.append("")
        sample_file.write_text("\n".join(program) + "\n", "utf8")
        fixture = None
        if guide in FIXTURES:
            fixture = make_fixture(root, FIXTURES[guide], page_blocks(page)[1].code)
        app = None
        if guide == "runtime-utilities":
            from orionis import Application

            guide_source = (DOCS / (page + ".md")).read_text("utf8")
            configured = next(b for b in selected if "DateTime.getLocale()" in b.code)
            before = "\n".join(guide_source.splitlines()[: configured.line - 1])
            dotenv = re.findall(r"^```dotenv\n(.*?)^```", before, re.M | re.S)[-1]
            (root / ".env").write_text(dotenv, "utf8")
            app = Application(base_path=root).create()
            runner.run(app.boot())
        for b in selected:
            importing = fixture is not None and b.ordinal == 2
            source = fixture if importing else sample_file
            offset = 0 if importing else starting[b.ordinal]
            tree = ast.parse(b.code)
            reached = set()
            names = set()
            declared = {
                node.name
                for node in ast.walk(tree)
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            }

            def tracer(frame, event, arg):
                if frame.f_code.co_filename != str(source):
                    return None
                if event == "line":
                    reached.add(frame.f_lineno - offset)
                elif (
                    event == "call"
                    and frame.f_code.co_name in declared
                    and 0
                    < frame.f_code.co_firstlineno - offset
                    <= len(b.code.splitlines())
                ):
                    names.add(frame.f_code.co_qualname)
                return tracer

            try:
                sys.settrace(tracer)
                try:
                    if importing:
                        ns = importlib.import_module(FIXTURES[guide]).__dict__
                    else:
                        ns = scope
                        exec(
                            compile(
                                "\n" * offset + b.code,
                                str(source),
                                "exec",
                                dont_inherit=True,
                            ),
                            ns,
                        )
                    extra = consume(b, ns, runner)
                    assert_examples(b, ns, runner)
                finally:
                    sys.settrace(None)
                observed = [
                    ast.unparse(n.test)
                    for n in ast.walk(tree)
                    if isinstance(n, ast.Assert) and n.lineno in reached
                ]
                if observed:
                    # Cite the verified expressions themselves. Include the boundary case when present.
                    witnesses = list(dict.fromkeys([observed[0], observed[-1]]))
                    count = (
                        "Una aserción verificada"
                        if len(observed) == 1
                        else f"{len(observed)} aserciones verificadas"
                    )
                    proof = count + ". " + " | ".join(witnesses)
                    if extra:
                        proof += ". " + extra
                elif extra:
                    proof = extra
                else:
                    raise AssertionError(
                        "Falta una comprobación del resultado del ejemplo."
                    )
                if names:
                    proof += " Cuerpos invocados: " + ", ".join(sorted(names)) + "."
                rows.append(b.result("ejecutado", proof))
            except Exception as e:
                import traceback

                fault = traceback.extract_tb(e.__traceback__)[-1]
                why = f"{type(e).__name__}: {e} ({Path(fault.filename).name}:{fault.lineno} {fault.line or ''})"
                rows.append(
                    b.result(
                        "bloqueado",
                        f"Ejecución de {guide} #{b.ordinal} en proyecto temporal.",
                        why,
                    )
                )
        if app:
            runner.run(app.aclose())
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_repo", type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "utilidades.tsv")
    args = parser.parse_args()
    source = check_origin(args.core_repo.resolve())
    pages = sorted({b.page for b in bloques({"utilities"})})
    env = {
        **os.environ,
        "PYTHONUTF8": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPATH": str(source),
    }
    for key in ("APP_TIMEZONE", "APP_LOCALE", "PYTHON_DOTENV_DISABLED"):
        env.pop(key, None)
    with TemporaryDirectory() as tmp:

        def one(page):
            output = Path(tmp) / (page.replace("/", "_") + ".json")
            sub = subprocess.run(
                [sys.executable, "-B", __file__, "--worker", page, str(output)],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf8",
                timeout=100,
            )
            if sub.returncode:
                raise RuntimeError(page + " " + sub.stderr[-1200:])
            return json.loads(output.read_text("utf8"))

        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = [r for group in pool.map(one, pages) for r in group]
    save(args.output, rows)
    print(Counter(r["estado"] for r in rows))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            rows = run_page(sys.argv[2])
        Path(sys.argv[3]).write_text(
            json.dumps(rows, ensure_ascii=False), encoding="utf8"
        )
    else:
        main()
