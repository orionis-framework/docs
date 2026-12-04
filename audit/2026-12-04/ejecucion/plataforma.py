"""Run the localized platform examples in fresh projects against the checked 1.10.3 release."""

import argparse
import ast
import asyncio
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, chdir, redirect_stdout, redirect_stderr
import inspect
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

from comun import AUDIT, HERE, backlog, page_blocks, save
from repetir import check_origin

SECTIONS = {"utilities", "environment", "application", "console"}
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def materialize(page, number, target):
    block = page_blocks(page)[number - 1]
    path = Path(target)
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(block.code, "utf8")


def fixtures(page, source):
    loc, slug = page.split("/", 1)
    for name in ("app", "config", "routes", "resources", "bootstrap"):
        shutil.copytree(
            source / name, Path(name), ignore=shutil.ignore_patterns("__pycache__")
        )
    shutil.copyfile(source / ".env.example", ".env")
    for path in ("routes/reports.py", "reports/input.txt", "storage/reports/input.txt"):
        f = Path(path)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("sample", "utf8")
    shutil.copyfile("routes/api.py", "routes/admin.py")
    shutil.copyfile("routes/console.py", "routes/reports.py")
    if slug == "application":
        materialize(page, 1, "app/http/controllers/app_info_controller.py")
    if slug.startswith("application/container"):

        def module(n, target, chapter):
            materialize(loc + "/application/container" + chapter, n, target)

        module(1, "app/services/greetings.py", "")
        module(
            5 if slug.endswith(("facades", "providers")) else 1,
            "app/services/catalog.py",
            "/providers"
            if slug.endswith(("facades", "providers"))
            else "/bindings-and-invocation",
        )
        module(2, "app/facades/catalog.py", "/facades")
        if slug.endswith("/providers"):
            module(6, "app/fixtures_provider.py", "/providers")
        module(7, "app/http/controllers/catalog_controller.py", "/providers")
        if slug.endswith("/scopes-and-concurrency"):
            module(1, "app/providers/work_provider.py", "/scopes-and-concurrency")
    if slug == "console/command-routing":
        materialize(page, 4, "app/services/report_runner.py")
    if slug == "console/commands-and-arguments":
        materialize(page, 4, "app/console/types.py")
    if slug == "console/scheduler-listeners":
        materialize(page, 1, "app/console/listeners/report_listener.py")


def signature(block):
    from orionis import Application
    from orionis.introspection import (
        ReflectionInstance,
        ReflectionModule,
        ModuleInspector,
    )
    from orionis.support.performance import PerformanceCounter
    from orionis.support.system import Workers
    from orionis.container.providers import ServiceProvider, DeferrableProvider
    from orionis.container.facades.facade import Facade
    from orionis.console.base import BaseCommand

    slug = block.page.split("/", 1)[1]
    owners = {
        "utilities/introspection/instances": ReflectionInstance,
        "utilities/introspection/modules": ReflectionModule,
        "utilities/introspection/module-discovery": ModuleInspector,
        "utilities/helpers/workers": Workers,
        "utilities/helpers/performance-counter": PerformanceCounter,
        "application/lifecycle": Application,
        "application/server-entrypoints": Application,
        "application/container/facades": Facade,
        "application/container/providers": ServiceProvider,
        "console/creating-commands": BaseCommand,
    }
    items = ast.parse(block.code).body
    if not items or not all(
        isinstance(n, FUNCTIONS)
        and len(n.body) == 1
        and isinstance(n.body[0], ast.Expr)
        and isinstance(n.body[0].value, ast.Constant)
        and n.body[0].value.value is Ellipsis
        for n in items
    ):
        return None
    declared = []
    for node in items:
        owner = DeferrableProvider if node.name == "provides" else owners[slug]
        canonical = inspect.getattr_static(owner, node.name)
        fn = (
            canonical.__func__
            if isinstance(canonical, (classmethod, staticmethod))
            else canonical
        )
        actual = inspect.signature(fn)
        code = ast.Module([node], type_ignores=[])
        ns = {}
        exec(
            compile(
                code,
                "<signature>",
                "exec",
                flags=__import__("__future__").annotations.compiler_flag,
            ),
            ns,
        )
        obj = ns[node.name]
        obj = getattr(obj, "__func__", obj)
        expected = inspect.signature(obj)
        fmt = lambda sig: [(p.name, p.kind, p.default) for p in sig.parameters.values()]
        if fmt(expected) != fmt(actual):
            raise AssertionError(
                f"{owner.__name__}.{node.name} {fmt(expected)} != {fmt(actual)}"
            )
        assert inspect.iscoroutinefunction(fn) == isinstance(node, ast.AsyncFunctionDef)
        declared.append(owner.__name__ + "." + node.name)
    return (
        "Parámetros, modalidades, defaults y asincronía contrastados con "
        + ", ".join(declared)
    )


def run_page(page, source):
    from orionis import Application
    from orionis.console import Console
    from orionis.console.contracts import ISchedule
    from plataforma_casos import exercise, prepare

    blocks = [b for b in backlog(SECTIONS) if b.page == page]
    loc, slug = page.split("/", 1)
    results = []
    with TemporaryDirectory() as td, chdir(td):
        root = Path(td)
        sys.path.insert(0, td)
        fixtures(page, source)
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        def run(value):
            return (
                loop.run_until_complete(asyncio.wait_for(value, 9))
                if inspect.isawaitable(value)
                else value
            )

        class PendingApplication(Application):
            pass

        unbuilt = PendingApplication(base_path=root)
        app = Application(base_path=root)
        if slug in ("application/bootstrap", "application/server-entrypoints"):
            schedule = None
        else:
            app.create()
            run(app.boot())
            schedule = run(app.make(ISchedule))
        probe = ModuleType("orionis_guide_platform")
        sys.modules[probe.__name__] = probe
        ns = probe.__dict__
        ns.update(app=app, schedule=schedule, self=Console())
        ctx = SimpleNamespace(
            app=app,
            unbuilt=unbuilt,
            ns=ns,
            run=run,
            root=root,
            slug=slug,
            loc=loc,
            schedule=schedule,
        )
        prepare(ctx)
        for block in blocks:
            try:
                declaration = signature(block)
                if declaration:
                    results.append(block.result("declaración", declaration))
                    continue
            except Exception as e:
                results.append(
                    block.result(
                        "bloqueado", "Se cotejó la firma con el objeto del tag.", str(e)
                    )
                )
                continue
            f = root / "examples" / f"example_{block.ordinal}.py"
            f.parent.mkdir(exist_ok=True)
            f.write_text(block.code, "utf8")
            ns["__file__"] = str(f)
            src = block.code
            tree = ast.parse(src)
            own = {
                n.name for n in tree.body if isinstance(n, FUNCTIONS + (ast.ClassDef,))
            }
            trace = set()
            ctx.returned = {}

            def observed(frame, event, arg):
                if event == "call" and frame.f_code.co_filename == str(f):
                    trace.add(frame.f_code.co_qualname)
                elif (
                    event == "return"
                    and frame.f_back
                    and frame.f_back.f_code.co_filename == str(f)
                    and frame.f_globals.get("__name__", "").startswith("orionis.")
                ):
                    ctx.returned[frame.f_code.co_name] = arg

            captures = io.StringIO()
            ctx.capture = captures
            try:
                with ExitStack() as stack:
                    stack.enter_context(redirect_stdout(captures))
                    stack.enter_context(redirect_stderr(captures))
                    stack.enter_context(patch("builtins.input", return_value="1"))
                    stack.enter_context(
                        patch("getpass.getpass", return_value="demo-credential")
                    )
                    stack.enter_context(
                        patch(
                            "builtins.breakpoint",
                            side_effect=AssertionError("unexpected breakpoint"),
                        )
                    )
                    prepare(ctx, block)
                    sys.setprofile(observed)
                    try:
                        result = eval(
                            compile(
                                src,
                                str(f),
                                "exec",
                                flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT,
                                dont_inherit=True,
                            ),
                            ns,
                        )
                        run(result)
                        report = exercise(ctx, block, tree, trace)
                    finally:
                        sys.setprofile(None)
                if report:
                    state, proof = report
                elif all(
                    isinstance(n, (ast.Import, ast.ImportFrom)) for n in tree.body
                ):
                    state, proof = (
                        "declaración",
                        "Se importaron "
                        + ", ".join(ast.unparse(n) for n in tree.body)
                        + ".",
                    )
                elif own and not (trace - {"<module>"} - own):
                    state, proof = (
                        "parcial",
                        "Se creó el tipo o la función en el proyecto temporal.",
                    )
                else:
                    raise AssertionError(
                        "Falta un testigo específico para la operación."
                    )
                checks = [
                    ast.unparse(n.test) for n in tree.body if isinstance(n, ast.Assert)
                ]
                if checks:
                    proof += " Aserción verificada: " + checks[0] + "."
                if state == "parcial":
                    results.append(
                        block.result(
                            state,
                            proof,
                            "El cuerpo de "
                            + ", ".join(sorted(own))
                            + " requiere un consumidor concreto.",
                        )
                    )
                    continue
                methods = sorted(
                    x
                    for x in trace
                    if x
                    not in {n.name for n in tree.body if isinstance(n, ast.ClassDef)}
                    and not x.startswith("<")
                    and "__annotate__" not in x
                )
                if methods:
                    proof += " Cuerpos observados: " + ", ".join(methods[:10]) + "."
                results.append(block.result(state, proof))
            except (Exception, SystemExit) as e:
                detail = (type(e).__name__ + ": " + str(e)).replace(
                    str(root), "<proyecto>"
                )
                if (
                    isinstance(e, SystemExit)
                    and slug == "utilities/helpers/debug"
                    and e.code == 1
                ):
                    results.append(
                        block.result(
                            "ejecutado",
                            "Debug.dd interrumpió el proceso de consola con SystemExit(1), capturado por la sonda.",
                        )
                    )
                    continue
                results.append(
                    block.result(
                        "parcial" if trace - {"<module>"} else "bloqueado",
                        "Se ejecutó el fragmento en un proyecto con los servicios de la etiqueta.",
                        detail[:450],
                    )
                )
        try:
            run(app.aclose())
        except Exception:
            pass
        loop.close()
        return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_repo", type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "plataforma.tsv")
    parser.add_argument("--page", action="append", default=[])
    args = parser.parse_args()
    source = check_origin(args.core_repo.resolve())
    pages = sorted({b.page for b in backlog(SECTIONS)})
    pages = [p for p in pages if not args.page or any(t in p for t in args.page)]
    env = {
        **os.environ,
        "PYTHONPATH": str(source),
        "PYTHONUTF8": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    with (AUDIT / "elementos.tsv").open(encoding="utf8") as f:
        import csv

        for r in csv.DictReader(f, delimiter="\t"):
            if r["símbolo"].startswith("env "):
                env.pop(r["símbolo"][4:], None)
    with TemporaryDirectory() as tmp:

        def one(page):
            out = Path(tmp) / (page.replace("/", "_") + ".json")
            cp = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    __file__,
                    "--worker",
                    page,
                    str(source),
                    str(out),
                ],
                env=env,
                cwd=tmp,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf8",
                timeout=110,
            )
            if cp.returncode:
                raise RuntimeError(page + " " + cp.stdout[-2200:])
            return json.loads(out.read_text("utf8"))

        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = [r for group in pool.map(one, pages) for r in group]
    save(args.output, rows)
    print(Counter(r["estado"] for r in rows))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        Path(sys.argv[4]).write_text(
            json.dumps(run_page(sys.argv[2], Path(sys.argv[3])), ensure_ascii=False),
            "utf8",
        )
    else:
        main()
