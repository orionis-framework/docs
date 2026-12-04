"""Run localized service examples in disposable per-page release applications."""

import argparse
from annotationlib import Format
import ast
import asyncio
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import AsyncExitStack
from dataclasses import Field, field, fields, is_dataclass
from enum import Enum
import inspect
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import ModuleType

from comun import HERE, backlog, page_blocks, read, save
from repetir import check_origin
from servicios_entorno import SECTIONS, construct, http_fixtures, kwargs, prepare, seed

FUNCS = (ast.AsyncFunctionDef, ast.FunctionDef)


def stub(node):
    return all(
        isinstance(x, ast.Pass)
        or isinstance(x, ast.Expr)
        and isinstance(x.value, ast.Constant)
        and (isinstance(x.value.value, str) or x.value.value is Ellipsis)
        for x in node.body
    )


def contract(b, node):
    from orionis.queues.contracts.driver import IQueueDriver
    from orionis.queues.contracts.manager import IQueueManager
    from orionis.queues.contracts.failed_repository import IFailedJobRepository
    from orionis.queues.contracts.worker import IWorker
    from orionis.queues.contracts.serializer import IJobSerializer
    from orionis.queues import functions
    from orionis.queues.drivers import database
    from orionis.support.facades import Queue

    if "/queues" not in b.page:
        return None
    from orionis.queues.provider import QueueProvider

    providers = (
        [functions, database, Queue]
        if node.name == "getFacadeAccessor"
        else [functions, database]
    )
    if "api-reference" in b.page:
        providers.extend(
            [QueueProvider, IQueueDriver]
            if node.name in {"register", "boot"}
            else [IQueueDriver]
        )
    elif "workers" in b.page:
        providers.append(IWorker)
    elif "failures" in b.page:
        providers.append(IFailedJobRepository)
    elif "jobs-and-dispatch" in b.page:
        providers.append(IJobSerializer)
    else:
        providers.append(IQueueManager)
    for obj in providers:
        member = getattr(obj, node.name, None)
        if member is not None:
            return member
    return None


def brief(value):
    if hasattr(value, "getStatusCode"):
        return f"{type(value).__name__} HTTP {value.getStatusCode()}"
    if hasattr(value, "status") and hasattr(value.status, "value"):
        return f"{type(value).__name__}({value.status.value})"
    if value is None or isinstance(value, (int, bool)):
        return str(value)
    if isinstance(value, dict):
        return "dict[" + ",".join(str(k) for k in list(value)[:7]) + "]"
    if isinstance(value, (list, set, tuple, str, bytes)):
        return f"{type(value).__name__}(len={len(value)})"
    return type(value).__name__


async def settle(result):
    if inspect.isawaitable(result):
        result = await result
    if hasattr(result, "__aiter__"):
        result = [item async for item in result]
    if hasattr(result, "__aenter__") and hasattr(result, "__aexit__"):
        async with result as opened:
            return "contexto abierto y cerrado (" + brief(opened) + ")"
    return brief(result)


def condition(error, root):
    msg = re.sub(
        r"0x[0-9a-fA-F]+", "<dirección>", str(error).replace(str(root), "<proyecto>")
    )
    return (type(error).__name__ + " " + " ".join(msg.split()))[:450]


async def probe(b, ns, app, root):
    tree = ast.parse(b.code)
    trace = []
    gaps = []
    did_work = False
    module = ModuleType("recipe_" + str(b.ordinal))
    sys.modules[module.__name__] = module
    env = module.__dict__
    env.update({k: v for k, v in ns.items() if not k.startswith("__")})
    env["__file__"] = str(root / "bootstrap" / "app.py")
    opts = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT
    try:
        code = compile(
            b.code, f"{b.page}:{b.line}", "exec", flags=opts, dont_inherit=True
        )
        result = eval(code, env)
        if inspect.isawaitable(result):
            await result
    except ValueError as e:
        if (
            b.page.endswith("/exceptions/contexts-and-transports")
            and str(e) == "audit-service-failure"
        ):
            return b.result(
                "ejecutado",
                "El servicio de prueba falló dentro de operation(worker); el bloque pasó por capture, propagó ValueError y cerró la aplicación.",
            )
        return b.result(
            "bloqueado",
            "Se inició la ejecución de las sentencias de nivel superior.",
            condition(e, root),
        )
    except Exception as e:
        return b.result(
            "bloqueado",
            "Se intentó ejecutar el cuerpo del bloque en una aplicación temporal 1.10.3.",
            condition(e, root),
        )
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.ClassDef, *FUNCS)):
            names = (
                [node.name]
                if hasattr(node, "name")
                else [n.asname or n.name.split(".")[0] for n in node.names]
            )
            ns.update({n: env[n] for n in names if n in env})

    from orionis.support.facades import Http

    http = await Http.resolve() if "/http-client" in b.page and app.isBooted else None

    async def invoke(fn, label):
        nonlocal did_work
        async with AsyncExitStack() as stack:
            if http and "Http.fake(" not in b.code:
                await stack.enter_async_context(http.fake(http_fixtures(http, tree)))
            if fn.__name__ == "handle_failure":
                from orionis.failure.enums.kernel_type import KernelContext

                scope = await stack.enter_async_context(app.beginScope())
                scope.set("kernel", KernelContext.HTTP)
            if fn.__name__ == "deliver_prepared":
                from servicios_smtp import smtp_recipe

                output = await smtp_recipe(fn, app)
            elif fn.__name__ == "fail_delivery":
                try:
                    fn()
                except RuntimeError as exc:
                    assert str(exc) == "delivery unavailable"
                    output = "RuntimeError previsto por run_delivery"
                else:
                    raise AssertionError("Faltó el fallo de entrega")
            elif fn.__name__ == "order_preview":
                try:
                    await fn(42)
                except env["OrderConflict"]:
                    pass
                else:
                    raise AssertionError("Faltó OrderConflict para 42")
                response = await fn(43)
                assert response.getStatusCode() == 200
                output = "OrderConflict para 42 y HTTP 200 para 43"
            elif label == "consume_until_stop":
                args = await kwargs(fn, env, app)
                assert args["shutdown"].is_set()
                assert await asyncio.wait_for(fn(**args), 5) == 0
                running = asyncio.Event()
                args["shutdown"] = running
                signal = asyncio.get_running_loop().call_later(0.15, running.set)
                try:
                    assert await asyncio.wait_for(fn(**args), 6) == 0
                finally:
                    signal.cancel()
                output = "Con la señal previa se devolvió 0 de inmediato. Con la señal durante run() el trabajador terminó con cero reservas."
            elif label == "WorkerRuntime.run":
                task = asyncio.create_task(fn())
                owner = fn.__self__
                try:
                    async with asyncio.timeout(5):
                        while owner.worker is None:
                            await asyncio.sleep(0.01)
                        owner.stop()
                        output = "stop() y " + brief(await task) + " reservas"
                finally:
                    if not task.done():
                        task.cancel()
                        await asyncio.gather(task, return_exceptions=True)
            else:
                args = await kwargs(fn, env, app)
                if label == "handle_failure":
                    from app.exceptions.handler import OrderConflict

                    args["exception"] = OrderConflict("audit")
                if label == "ReportLinks.privateLink":
                    args["disk_name"] = "s3"
                result = fn(**args)
                if inspect.isawaitable(result):
                    result = await asyncio.wait_for(result, timeout=8)
                output = await settle(result)
                from servicios_observar import verify

                observed = await verify(b, label, result, args)
                if observed:
                    output += "; " + observed
        trace.append(label + " → " + output)
        did_work = True

    for node in tree.body:
        try:
            if isinstance(node, FUNCS):
                obj = env[node.name]
                if stub(node):
                    target = contract(b, node)
                    if target:
                        actual = inspect.signature(
                            target, annotation_format=Format.STRING
                        )
                        advertised = inspect.signature(
                            obj.__func__ if isinstance(obj, classmethod) else obj,
                            annotation_format=Format.STRING,
                        )

                        def shape(sig):
                            return [
                                (p.name, p.kind, p.default)
                                for p in sig.parameters.values()
                                if p.name != "cls"
                            ]

                        if shape(actual) != shape(advertised):
                            raise ValueError("firma distinta " + str(actual))
                        trace.append(node.name + " cotejada con " + target.__qualname__)
                    else:
                        trace.append(
                            "Firma cargada " + node.name + " (cuerpo ilustrativo)"
                        )
                else:
                    await invoke(obj, node.name)
            elif isinstance(node, ast.ClassDef):
                cls = env[node.name]
                if issubclass(cls, Enum):
                    trace.append(node.name + " miembros " + ",".join(cls.__members__))
                    continue
                if issubclass(cls, BaseException):
                    trace.append(
                        node.name + " instanciada (" + type(cls("audit")).__name__ + ")"
                    )
                    continue
                methods = [
                    n
                    for n in node.body
                    if isinstance(n, FUNCS)
                    and (not n.name.startswith("_") or n.name == "__call__")
                ]
                if inspect.isabstract(cls):
                    trace.append(
                        node.name
                        + " abstracta: "
                        + ",".join(sorted(cls.__abstractmethods__))
                    )
                    continue
                obj = await construct(cls, env, app)
                trace.append("Construido " + node.name)
                if not methods and is_dataclass(cls):
                    trace.append(
                        "Campos " + ",".join(f.name for f in fields(obj))[:145]
                    )
                for member in methods:
                    if stub(member):
                        continue
                    try:
                        await invoke(
                            getattr(obj, member.name), node.name + "." + member.name
                        )
                    except Exception as e:
                        gaps.append(member.name + " — " + condition(e, root))
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                target = (
                    node.targets[0] if isinstance(node, ast.Assign) else node.target
                )
                if isinstance(target, ast.Name) and target.id in env:
                    val = env[target.id]
                    if isinstance(val, Field) and callable(val.default_factory):
                        val = val.default_factory()
                    elif isinstance(node.value, ast.Lambda):
                        val = val()
                    trace.append(target.id + " → " + brief(val))
                    ns[target.id] = env[target.id]
            if not isinstance(node, (ast.Import, ast.ImportFrom, ast.ClassDef, *FUNCS)):
                if any(
                    isinstance(n, (ast.Await, ast.Assert, ast.Call))
                    for n in ast.walk(node)
                ):
                    did_work = True
        except Exception as e:
            gaps.append(
                getattr(node, "name", type(node).__name__) + " — " + condition(e, root)
            )
    asserts = sum(isinstance(n, ast.Assert) for n in tree.body)
    calls = [
        n.value
        for n in tree.body
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)
    ]
    if calls and all(
        isinstance(c.func, ast.Attribute)
        and isinstance(c.func.value, ast.Name)
        and c.func.value.id == "Route"
        for c in calls
    ):
        from orionis.support.facades import Route

        router = await Route.resolve()
        routes = router.export()["routes"]
        expected = [
            c.args[0].value
            for c in calls
            if c.args and isinstance(c.args[0], ast.Constant)
        ]
        actual = [r["path"] for r in routes]
        missing = [path for path in expected if path not in actual]
        if missing or not actual:
            gaps.append(
                "La exportación del router carece de " + ", ".join(missing or ["rutas"])
            )
        trace.append(
            "Router.export() → "
            + ", ".join(path for path in actual if path in expected or not expected)[
                -230:
            ]
        )
        if not any(isinstance(n, (ast.ClassDef, *FUNCS)) for n in tree.body):
            did_work = False
    if asserts:
        trace.append(f"{asserts} assert de nivel superior aprobados")
    if not trace:
        trace.append(
            "Sentencias de nivel superior ejecutadas: "
            + ", ".join(
                ast.unparse(n.func)
                for node in tree.body
                if not isinstance(node, (ast.ClassDef, *FUNCS))
                for n in ast.walk(node)
                if isinstance(n, ast.Call)
            )[:180]
            if did_work
            else "Importaciones resueltas: "
            + ", ".join(
                a.name
                for n in tree.body
                if isinstance(n, (ast.Import, ast.ImportFrom))
                for a in n.names
            )[:180]
        )
    state = (
        (
            "parcial"
            if did_work or any(t.startswith("Construido") for t in trace)
            else "bloqueado"
        )
        if gaps
        else ("ejecutado" if did_work else "declaración")
    )
    return b.result(state, " | ".join(trace), "; ".join(gaps))


async def replay(page, root):
    from bootstrap.app import app
    from orionis.foundation.config.http_client import HttpClientProfile
    from orionis.environment import Env
    from orionis.foundation.enums.lifespan import Lifespan
    from orionis.foundation.enums.runtimes import Runtime

    results = []
    from orionis.foundation.contracts.application import IApplication
    from types import SimpleNamespace

    async def warm_resources():
        return None

    async def fail_service():
        raise ValueError("audit-service-failure")

    ns = {
        "app": app,
        "Env": Env,
        "field": field,
        "HttpClientProfile": HttpClientProfile,
        "Lifespan": Lifespan,
        "Runtime": Runtime,
        "IApplication": IApplication,
        "warm_resources": warm_resources,
        "service": SimpleNamespace(run=fail_service),
    }
    pending = {b.ordinal for b in backlog(SECTIONS) if b.page == page}
    try:
        for b in sorted(page_blocks(page), key=lambda b: b.ordinal == 1):
            if b.ordinal in pending and (
                page.endswith("/http-client/configuration")
                and b.ordinal == 3
                or page.endswith("/getting-started/architecture-and-lifecycle")
                and b.ordinal in {1, 2, 3, 5}
            ):
                results.append(await probe(b, ns, app, root))
                pending.remove(b.ordinal)
        if not app.isBooted:
            app.create()
        await seed(app)
        for b in page_blocks(page):
            if b.ordinal in pending:
                results.append(await probe(b, ns, app, root))
    finally:
        await app.aclose()
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core", type=Path)
    parser.add_argument("--page")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--filter", default="")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.page:
        source = args.core.resolve()
        with TemporaryDirectory(ignore_cleanup_errors=True) as path:
            previous = Path.cwd()
            try:
                prepare(Path(path), source, args.page)
                rows = asyncio.run(replay(args.page, Path(path)))
                save(args.output, rows)
            finally:
                import os

                os.chdir(previous)
        return
    source = check_origin(args.core.resolve())
    pages = sorted({b.page for b in backlog(SECTIONS) if args.filter in b.page})
    with TemporaryDirectory() as tmp:

        def run(pair):
            i, page = pair
            path = Path(tmp) / f"{i}.tsv"
            cmd = [
                sys.executable,
                "-X",
                "utf8",
                "-B",
                __file__,
                str(source),
                "--page",
                page,
                "--output",
                str(path),
            ]
            res = subprocess.run(cmd, capture_output=True, timeout=180)
            if res.returncode:
                raise RuntimeError(
                    page + "\n" + res.stderr.decode("utf-8", errors="replace")[-1800:]
                )
            return read(path)

        with ThreadPoolExecutor(args.workers) as pool:
            results = [r for group in pool.map(run, enumerate(pages)) for r in group]
    target = args.output or HERE / "servicios.tsv"
    if args.filter and target.exists():
        results.extend(r for r in read(target) if r["página"] not in pages)
    save(target, results)
    print(Counter(r["estado"] for r in results))


if __name__ == "__main__":
    main()
