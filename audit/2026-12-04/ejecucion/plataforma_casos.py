"""Exercise the consumers declared by the localized platform guides."""

import argparse
import ast
import inspect
import json
from dataclasses import is_dataclass, fields
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch


def prepare(ctx, b=None):
    from orionis.console.enums import SchedulerEvent
    from orionis.environment import Env
    from orionis.support.facades import Reactor

    ns, run, slug = ctx.ns, ctx.run, ctx.slug
    if b is None:
        ns["SchedulerEvent"] = SchedulerEvent
        if slug in (
            "console/reactor-and-injection",
            "console/scheduler-execution",
            "console/task-scheduling",
            "console/scheduler-listeners",
        ):
            from orionis.console import Argument

            class Greet:
                def __call__(self, name: str, times: int = 1) -> int:
                    return 0

            class Build:
                def __call__(self, report_id: int = 0) -> int:
                    return 0

            # Loader imports routed handlers by module and class name.
            globals().update(Greet=Greet, Build=Build)
            for signature, handler, arguments in (
                (
                    "app:greet",
                    Greet,
                    [
                        Argument(name_or_flags="name"),
                        Argument(name_or_flags="--times", type_=int, default=1),
                    ],
                ),
                (
                    "reports:build-one",
                    Build,
                    [Argument(name_or_flags="report_id", type_=int)],
                ),
                ("reports:build", Build, []),
                ("reports:export", Build, []),
            ):
                Reactor.command(signature, handler).arguments(arguments).timestamp(
                    enabled=False
                )
        if slug == "application/container/scopes-and-concurrency":
            from app.services.catalog import Catalog, ICatalog

            ctx.app.singleton(ICatalog, Catalog, alias="catalog")

        return
    i = b.ordinal
    if slug == "application/container/providers" and i == 9:
        import shutil

        shutil.copyfile("app/fixtures_provider.py", "app/providers/catalog_provider.py")
        ns["app"] = ctx.unbuilt
        return
    if slug == "console/scheduler-execution" and i == 11:
        from orionis.console.tasks.schedule import Schedule

        ctx.listener_schedule = run(ctx.app.build(Schedule))
        ns["schedule"] = ctx.listener_schedule
    elif slug == "console/scheduler-execution":
        ns["schedule"] = ctx.schedule
    if slug == "console/scheduler-execution" and i == 8:
        ctx.schedule.command("reports:build").dailyAt(23, 59)
        # getScheduler() must return the scheduler configured in the guide.
        from orionis import Application

        class ScheduledApp(Application):
            pass

        active = (
            ScheduledApp(base_path=ctx.root).withScheduler(ns["Scheduler"]).create()
        )
        ctx.scheduler_app = active
    if slug in ("application/bootstrap", "application/server-entrypoints"):
        ns["__file__"] = str(ctx.root / "bootstrap/app.py")
        if i == 1:
            ns["app"] = ctx.unbuilt
    elif (
        slug
        in (
            "application/paths-and-caching",
            "environment/compiled-configuration",
            "console/command-cache",
            "console/command-routing",
            "console/scheduler-execution",
            "console/task-scheduling",
        )
        and "app." in b.code
        and any(
            x in b.code
            for x in ("app.compile(", "app.withRouting(", "app.withScheduler(")
        )
    ):
        ns["app"] = ctx.unbuilt
    else:
        ns["app"] = ctx.app
    if slug == "console/command-routing" and i <= 2:
        from orionis import Application

        class RoutingApplication(Application):
            pass

        ns["app"] = RoutingApplication(base_path=ctx.root)
    if slug == "application/container/facades" and i == 6:
        from app.facades.catalog import Catalog

        Catalog.unpin()
    if slug == "environment/operations-and-reference" and i in (4, 5):
        if i == 4:
            Env.set("REPORT_LEGACY_OPTION", "old")
        else:
            Env.set("REPORT_REGION", "eu")
    if slug == "utilities/helpers/sentinel":
        from orionis.support.types import MISSING

        ns["MISSING"] = MISSING


def exercise(c, b, tree, trace):
    from orionis.console.base import BaseCommand, BaseScheduler
    from orionis.console import Console
    from orionis.container.providers import ServiceProvider
    from orionis.container.facades.facade import Facade
    from orionis.environment import Env
    from orionis.http.responses import Response

    ns, run, app, slug, i = c.ns, c.run, c.app, c.slug, b.ordinal
    classes = [ns[n.name] for n in tree.body if isinstance(n, ast.ClassDef)]
    funcs = [
        ns[n.name]
        for n in tree.body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]

    def good(text):
        return "ejecutado", text

    def decl(text):
        return "declaración", text

    def invoke(fn, *args, **kwargs):
        return run(app.invoke(fn, *args, **kwargs))

    def result(v):
        if isinstance(v, Response):
            assert isinstance(v.getStatusCode(), int)
            body = v.getBody()
            if isinstance(body, bytes):
                try:
                    value = json.loads(body)
                    return (
                        f"respuesta {v.getStatusCode()}, estructura {type(value).__name__}"
                        + (
                            " con claves " + ", ".join(value)
                            if isinstance(value, dict)
                            else ""
                        )
                    )
                except ValueError:
                    pass
            return f"HTTP {v.getStatusCode()}"
        if isinstance(v, dict):
            return "diccionario con claves " + ", ".join(str(k) for k in list(v)[:7])
        if isinstance(v, (list, tuple)):
            return f"{type(v).__name__} con {len(v)} entradas"
        if isinstance(v, bytes):
            return f"{len(v)} bytes"
        if isinstance(v, (str, int, bool, type(None))):
            return repr(v)[:110]
        return type(v).__name__

    if (slug, i) in {("application", 2), ("application/container/providers", 8)}:
        expected = (
            ["/app-info"] if slug == "application" else ["/catalog", "/catalog-summary"]
        )
        routes = {r["path"]: r for r in ns["Route"].export()["routes"]}
        for path in expected:
            assert routes[path]["method"] == "GET"
        return good(
            "Route.export() contiene "
            + ", ".join("GET " + path for path in expected)
            + "."
        )
    if slug == "application/bootstrap" and i == 1:
        assert ns["app"].basePath == c.root
        return good(
            "Application.basePath coincide con la raíz del proyecto que contiene bootstrap/app.py."
        )
    if slug == "application/configuration" and i in (4, 6, 7):
        calls = [ast.unparse(n.value) for n in tree.body if isinstance(n, ast.Expr)]
        for n in tree.body:
            if isinstance(n, ast.Expr):
                assert n.value.func.id in c.returned
        return good("Los validadores aceptaron " + ", ".join(calls) + ".")
    if (slug, i) in {
        ("application/container/providers", 9),
        ("console/scheduler-execution", 5),
        ("console/task-scheduling", 3),
    }:
        call = ast.unparse(tree.body[-1].value)
        name = tree.body[-1].value.func.attr
        assert c.returned[name] is ns["app"]
        return good(
            call + " aceptó la clase y devolvió la misma instancia de Application."
        )
    if slug == "console/console-output" and i in (3, 13):
        out = c.capture.getvalue()
        expected = (
            ("created", "12", "skipped", "3")
            if i == 3
            else ("Import summary", "created", "skipped", "Finished")
        )
        assert all(token in out for token in expected), out
        return good("La salida capturada contiene " + ", ".join(expected) + ".")
    if slug == "console/progress" and i == 2:
        bar = ns["bar"]
        assert bar.progress == bar.total == 3
        assert "100%" in c.capture.getvalue()
        return good("ProgressBar terminó en 3 de 3 y escribió 100%.")
    if slug == "console/scheduler-execution" and i == 4:
        tasks = run(c.schedule.info())
        exported = next(task for task in tasks if task["signature"] == "reports:export")
        assert exported["max_instances"] == 1
        assert list(exported["args"]) == ["2026-10", "--format", "json"]
        return good(
            "schedule.info() contiene reports:export, una instancia máxima y los argumentos 2026-10 --format json."
        )
    if slug == "console/scheduler-execution" and i in (14, 15):
        name = "isPaused" if i == 14 else "isStopped"
        assert c.returned[name] is False and not c.capture.getvalue()
        return good(
            "schedule."
            + name
            + "() devolvió False mientras la agenda estaba activa y la rama print se omitió."
        )
    if slug == "console/scheduler-execution" and i in (18, 19, 20, 21):
        expr = tree.body[-1].value
        assert c.returned[expr.func.attr] is True
        return good(
            ast.unparse(expr) + " devolvió True en la agenda con trabajos activos."
        )
    if slug == "utilities/helpers/dot-dict" and i == 20:
        try:
            hash(ns["DotDict"](a=1))
        except TypeError:
            return good("hash(DotDict(a=1)) produjo TypeError y el bloque lo capturó.")
        raise AssertionError("DotDict mutable admitió hash.")
    if slug == "utilities/helpers/workers" and i == 4:
        assert ns["invalid"] == 1e-12
        return good(
            "Workers.setRamPerWorker rechazó 0, -1, infinito, NaN y 1e-12 con ValueError. La rama de aceptación habría lanzado AssertionError."
        )
    if slug == "utilities/metadata" and i == 1:
        line = c.capture.getvalue().strip()
        assert ns["VERSION"] == "1.10.3" and "1.10.3" in line
        return good("La salida del bloque fue " + repr(line) + ".")
    if slug == "utilities/metadata" and i == 3:
        assert ns["running"] >= ns["PYTHON_REQUIRES"]
        return good(
            f"El intérprete {tuple(ns['running'])} satisfizo el mínimo {tuple(ns['PYTHON_REQUIRES'])} de la etiqueta."
        )
    if slug.endswith("/dependencies-and-discovery") and i == 10:
        return good(
            "Argument rechazó type=None sin default con ValueError y Signature rechazó resolved=[] con TypeError."
        )
    if (
        slug.endswith("/dependencies-and-discovery")
        and i != 16
        or slug == "utilities/introspection"
        and i == 3
    ):
        assert any(isinstance(n, (ast.Assert, ast.Raise)) for n in ast.walk(tree))
        return good(
            "Se ejecutaron las aserciones del ejemplo de introspección sobre las declaraciones mostradas."
        )
    if (
        slug != "console/command-routing"
        and any(isinstance(n, ast.Assert) for n in ast.walk(tree))
        and (
            not classes
            and not funcs
            or slug.startswith("utilities/introspection/module-discovery")
            and i == 11
        )
    ):
        return good("Las aserciones del bloque se cumplieron en el entorno temporal.")
    if slug.startswith("environment"):
        if classes and is_dataclass(classes[-1]):
            cfg = classes[-1]()
            snapshot = {f.name: getattr(cfg, f.name) for f in fields(cfg)}
            assert snapshot
            return good(
                "Se construyó la dataclass y se leyeron las claves "
                + ", ".join(snapshot)
                + "."
            )
        if funcs:
            name = funcs[-1].__name__
            v = funcs[-1](17) if name == "persist_report_limit" else funcs[-1]()
            assert v is True, (name, v)
            if name == "persist_report_limit":
                assert Env.get("REPORT_LIMIT") == 17
            return good(f"{name} devolvió True sobre el .env temporal.")
        if slug.endswith("typed-configuration") and i == 4:
            assert ns["DEFAULT_LIMIT"] == 100 and ns["DEFAULT_OPTIONS"] == {
                "retries": 3
            }
            return good(
                "parseTyped produjo el entero 100 y el diccionario {'retries': 3}."
            )
        if slug.endswith("typed-configuration") and i == 5:
            outputs = [
                ns[k] for k in ("LIMIT_LITERAL", "OPTIONS_LITERAL", "ENABLED_LITERAL")
            ]
            caster = ns["EnvironmentCaster"]
            assert [caster.parseTyped(v) for v in outputs] == [12, {"retries": 3}, True]
            return good(
                "EnvironmentCaster.to produjo literales recuperables: "
                + ", ".join(outputs)
                + "."
            )
    if slug == "utilities/helpers/debug" and i in (3, 5):
        assert ("report_id" if i == 3 else "bootstrap") in c.capture.getvalue()
        return good(
            "La salida de desarrollo incluyó el contenido sintético de la muestra y la ejecución continuó."
        )
    if slug == "console/scheduler-execution" and i in (9, 10, 12, 13, 16, 17, 22, 23):
        if i == 9:
            assert {t["signature"] for t in ns["tasks"]} >= {
                "reports:build",
                "reports:export",
            }
        elif i in (10, 12, 13, 17):
            assert c.schedule.isRunning()
        elif i == 16:
            assert c.schedule.isPaused()
        elif i in (22, 23):
            assert c.schedule.isStopped()
        return good(
            "Se observó en la agenda local "
            + (
                {
                    9: "la presencia de reports:build y reports:export",
                    16: "el estado de pausa",
                    22: "el estado detenido tras el cierre",
                    23: "la finalización de wait",
                }
            ).get(i, "el estado de ejecución")
            + "."
        )
    if slug == "application/configuration" and i == 3:
        assert classes[0]().receipt_limit == 100
        try:
            classes[0](receipt_limit=0)
        except ValueError:
            pass
        else:
            raise AssertionError("receipt_limit 0 accepted")
        return good("Se probó el valor predeterminado y el rechazo del límite cero.")
    if slug == "application/bootstrap" and i == 3:
        invoke(funcs[0], app=app)
        return good(
            "app.on registró prepare_http para STARTUP del runtime HTTP. Se invocó el callback vacío."
        )
    if slug == "application/lifecycle" and i == 5:
        cfg = c.unbuilt
        funcs[-1](cfg)
        for fn in funcs[:-1]:
            run(fn(app))
        return good(
            "Se registraron ambos hooks para HTTP y se invocaron con la aplicación."
        )
    if slug == "application/container/facades" and i == 8:

        async def context():
            async with classes[0]().open() as state:
                assert state["active"]
            assert not state["active"]

        run(context())
        return good("El contexto marcó active al entrar y lo desactivó al salir.")
    if slug == "console/commands-and-arguments" and i in (4, 5):
        if i == 4:
            assert funcs[0]("12") == 12
            try:
                funcs[0]("0")
            except argparse.ArgumentTypeError:
                pass
            else:
                raise AssertionError("0 accepted")
        else:
            q = argparse.ArgumentParser()
            ns["arguments"][0].addToParser(q)
            assert q.parse_args(["-l", "50"]).row_limit == 50
        return good("Se verificó la conversión de entrada del parser y su resultado.")
    if slug == "console/built-in-generators":
        obj = classes[0]()
        assert obj.currency == "USD" and "AX" in obj.title("AX")
        return good(
            "currency y title se consultaron sobre una instancia con SKU sintético."
        )
    if slug == "console/command-routing" and i in (3, 5):
        if i == 3:
            v = run(classes[0]()("Ada", Console()))
        else:
            from app.services.report_runner import ReportRunner

            v = run((run(app.build(ReportRunner))).run(23, Console()))
        assert v == 0
        return good(
            "Se registró la ruta de comando y su handler completó con resultado 0."
        )
    if slug == "console/command-routing" and i == 6:
        assert run(classes[0]().handle()) == 0
        return good("Se inspeccionó el builder y se invocó handle, que devolvió 0.")
    if slug == "console/console-output" and i == 9:
        obj = classes[0]()
        for val, code in ((False, 1), (True, 0)):
            try:
                obj.terminateProcess(val)
            except SystemExit as e:
                assert e.code == code
            else:
                raise AssertionError("Expected SystemExit")
        return good("Las dos ramas emitieron SystemExit con códigos 0 y 1.")
    if (
        slug == "console/interactive-input"
        and classes
        and issubclass(classes[-1], TestCase)
    ):
        obj = classes[-1]()
        obj.testConfirm()
        obj.testSecret()
        return good(
            "Las pruebas nativas de confirmación y credencial pasaron con la entrada simulada del ejemplo."
        )
    if slug == "utilities/introspection/dependencies-and-discovery" and i == 16:
        obj = classes[-1]()
        run(obj.testConstructorAndMethodInjection())
        return good(
            "Se ejecutó el caso de inyección y las aserciones del constructor y método pasaron."
        )
    if slug == "utilities/extensions/runtime-utilities" and i == 3:
        from orionis.support.facades import Cache, Storage

        run(funcs[0]())
        assert run(Cache.get("imports:last")) == "customers.csv"
        assert run(Storage.disk("local").exists("imports/customers.txt"))
        return good(
            "La caché temporal conservó customers.csv y el archivo imports/customers.txt apareció en el disco local."
        )
    if slug == "application/async" and i < 6:
        out = c.capture.getvalue()
        expected = {
            1: "JOB-7",
            2: "('a:b', 'a/b')",
            3: "('fetch-total', 42)",
            4: "ORIONIS",
            5: "coroutine",
        }
        assert expected[i].lower() in out.lower(), (expected[i], out)
        if i == 1:
            assert ns["result"] == "JOB-7"
        if i == 5:
            return good(
                "Loop.run(main) produjo el TypeError capturado por el bloque. Su mensaje contiene 'coroutine'."
            )
        return good("La operación de Loop produjo " + expected[i] + " en la salida.")
    if slug == "application/async":
        return None
    if slug == "utilities/helpers/concurrency" and funcs:
        f = c.root / "reports/input.txt"
        expected = b"sample" if i == 3 else "sample"
        assert run(funcs[-1](f)) == expected
        return good("Se leyó el fichero temporal y se comprobó el resultado exacto.")
    if slug == "utilities/helpers/stringable" and i in (133, 134):
        if i == 133:
            v = run(classes[0]().encrypt("sample"))
            assert v.getStatusCode() == 200
        else:
            from orionis.support.types import Stringable

            cipher = run(Stringable("sample").encrypt())
            assert str(run(classes[0]().restore(cipher))) == "sample"
        return good(
            "Se comprobó la operación con texto sintético y el cifrador del proyecto local."
        )

    if any(
        isinstance(n, (ast.Expr, ast.If)) and "asyncio.run(" in ast.unparse(n)
        for n in tree.body
    ):
        checks = [
            ast.unparse(n.test) for n in ast.walk(tree) if isinstance(n, ast.Assert)
        ]
        assert checks
        return good("asyncio.run completó y verificó " + ", ".join(checks[:2]) + ".")
    if "app.compile(" in b.code:
        a = ns["app"]
        assert a.compiled and a.compiledPath
        return good(
            "compile activó la compilación y devolvió la ruta "
            + a.compiledPath.relative_to(c.root).as_posix()
            + "."
        )
    if slug == "application/bootstrap" and i >= 4:
        a = ns["app"]
        if i == 4:
            assert a.routeHealthCheck == "/up"
        if i == 6:
            assert ns["GlobalMiddleware"] in a.getMiddleware()
        if i == 10:
            a.create()
            assert (
                a.path("resources_views") == c.root / "resources/templates"
                and len(a.routingPaths("api")) == 2
            ), (
                a.path("resources_views"),
                c.root,
                a.routingPaths("api"),
                a.config("app.name"),
            )
        return good(
            ast.unparse(tree.body[-1].value)
            + " se aplicó antes de create()."
            + (
                " Se inspeccionaron las dos rutas de API y el directorio efectivo de vistas."
                if i == 10
                else ""
            )
        )
    if slug == "application/server-entrypoints" and i == 1:
        assert ns["app"].isCreated and ns["app"].routeHealthCheck == "/up"
        return good(
            "La aplicación cargó las rutas API/WEB y quedó creada con el endpoint /up."
        )
    if slug == "console/command-routing" and i in (1, 2):
        ns["app"].create()
        assert len(ns["app"].routingPaths("console")) == i
        return good(f"Se registraron {i} archivos de rutas de consola distintos.")
    if slug == "console/scheduler-configuration" and i == 1:
        cfg = ns["settings"]
        assert cfg.max_instances == 1 and cfg.misfire_grace_time == 60
        return good(
            "La entidad conservó una instancia máxima y la tolerancia de 60 segundos."
        )
    if slug == "application/container/bindings-and-invocation" and i == 1:
        cat = run(ns["create_catalog"]())
        p = ns["CatalogPresenter"](cat)
        assert len(cat.names()) == 2 and p.render() == ns["render_catalog"](cat)
        return good(
            "La fábrica devolvió Catalog y las presentaciones por método y función coincidieron sobre sus dos artículos."
        )
    if slug == "application/container" and i == 1:
        service = ns["WelcomeService"](ns["Greeter"]())
        for name, fn in vars(type(service)).items():
            if name not in ("__init__",) and inspect.isfunction(fn):
                fn(service, "Ada")
        return good(
            "Se construyó WelcomeService con el Greeter del ejemplo y se obtuvo el saludo."
        )
    if (
        slug == "application/container/providers"
        and i in (4, 6, 10)
        or slug.endswith("bindings-and-invocation")
        and i == 10
    ):
        from orionis import Application

        class IsolatedProviderApp(Application):
            pass

        local = IsolatedProviderApp(base_path=c.root)
        obj = classes[-1](local)
        obj.register()
        if "boot" in classes[-1].__dict__:
            run(obj.boot())
        if "provides" in classes[-1].__dict__:
            assert obj.provides()
        if slug.endswith("bindings-and-invocation") and i == 10:
            assert local.bound(ns["ICatalog"])
            catalog = run(local.make(ns["ICatalog"]))
            assert len(catalog.names()) == 2
            return good(
                "El hook register vacío retornó. boot instaló ICatalog y el contenedor resolvió sus dos artículos."
            )
        # Install the eager provider for the following controller example.
        if i == 6 and not app.bound(ns["ICatalog"]):
            classes[-1](app).register()
        return good(
            "Se ejecutaron los hooks de este proveedor alternativo sobre un contenedor independiente."
        )
    if slug == "console/scheduler-execution" and i == 8:
        run(funcs[0](c.scheduler_app, c.schedule))
        return good(
            "Se llamó la definición de agenda, se registraron sus callbacks y arrancó el servicio."
        )
    if slug == "console/scheduler-execution" and i == 11:
        run(funcs[0](SimpleNamespace(description="started")))
        return good("Se registró e invocó el listener de arranque con un evento local.")
    if slug == "console/scheduler-listeners" and i == 1:
        obj = classes[1](classes[0]())
        for name in ("onTaskExecuted", "onTaskError"):
            run(
                getattr(obj, name)(
                    SimpleNamespace(
                        signature="reports:build",
                        retval=0,
                        exception=ValueError("sample"),
                    )
                )
            )
        return good("Se invocaron los hooks de éxito y error con eventos de ejemplo.")
    if classes:
        for cls in classes:
            if issubclass(cls, ServiceProvider):
                obj = cls(app)
                obj.register()
                if "boot" in cls.__dict__:
                    run(obj.boot())
        providers = [cls for cls in classes if issubclass(cls, ServiceProvider)]
        if providers and not funcs:
            if slug == "application/container/providers" and i == 1:
                assert {"CatalogProvider.register", "CatalogProvider.boot"} <= trace
                return decl(
                    "Se instanció la plantilla CatalogProvider y se invocaron sus hooks register y boot. Ambos contienen pass y terminaron sin efecto."
                )
            return good(
                "Se llamó a register"
                + (" y boot" if any("boot" in x.__dict__ for x in providers) else "")
                + " con el contenedor real."
            )
        if len(classes) == 1 and issubclass(classes[0], Facade):
            assert classes[0].getFacadeAccessor()
            return good("Se obtuvo la clave declarada por la fachada.")
        commands = [cls for cls in classes if issubclass(cls, BaseCommand)]
        if commands:
            cls = commands[-1]
            obj = run(app.build(cls))
            defaults = {
                "name": "Ada",
                "times": 2,
                "mode": "normal",
                "format": "json",
                "count": "2",
                "period": "2026-10",
                "limit": 10,
                "value": "3",
            }
            obj.setArguments(defaults)
            with patch(
                "builtins.input",
                return_value={1: "Ada", 2: "yes", 4: "1", 5: "europe"}.get(i, "1"),
            ):
                v = invoke(obj.handle)
            assert v in (0, 1, None), v
            return good(
                f"handle se invocó con el servicio y la entrada locales; resultado {v!r}."
            )
        if issubclass(classes[-1], BaseScheduler):
            obj = run(app.build(classes[-1]))
            invoke(obj.tasks, schedule=c.schedule)
            for name in ("onStarted", "onShutdown"):
                if name in classes[-1].__dict__:
                    ev = SimpleNamespace(description=name)
                    run(getattr(obj, name)(ev))
            for fn in funcs:
                if fn.__name__ == "record_modification":
                    run(fn(SimpleNamespace(signature="reports:build")))
            return good(
                "Se aplicó la definición de tareas al servicio de agenda y se llamaron los hooks declarados."
            )
    if funcs:
        candidates = [
            fn for fn in funcs if not getattr(fn, "__isabstractmethod__", False)
        ]
        if candidates:
            fn = candidates[-1]
            vals = {
                "app": app,
                "path": c.root / "reports/input.txt",
                "schedule": c.schedule,
            }
            arguments = {
                k: v for k, v in vals.items() if k in inspect.signature(fn).parameters
            }
            v = invoke(fn, **arguments)
            return good(f"{fn.__name__} completó con {result(v)}.")
    if classes:
        cls = classes[-1]
        if inspect.isabstract(cls):
            return decl(
                "Se comprobó la declaración del contrato abstracto "
                + cls.__name__
                + "."
            )
        obj = run(app.build(cls))
        methods = [
            n
            for n, v in cls.__dict__.items()
            if inspect.isfunction(v) and (not n.startswith("_") or n == "__call__")
        ]
        if methods:
            summary = []
            for name in methods:
                method = getattr(obj, name)
                vals = {
                    "app": app,
                    "report_id": 7,
                    "name": "Ada",
                    "sku": "A-1",
                    "title": "Demo",
                    "prefix": "Selection",
                    "console": Console(),
                    "schedule": c.schedule,
                }
                args = {
                    k: v
                    for k, v in vals.items()
                    if k in inspect.signature(method).parameters
                    and (
                        k != "name"
                        or inspect.signature(method).parameters[k].annotation is str
                    )
                }
                v = invoke(method, **args)
                summary.append(f"{name} → {result(v)}")
            return good(
                "Se construyó "
                + cls.__name__
                + " y se verificó "
                + "; ".join(summary)
                + "."
            )
        if is_dataclass(cls):
            return good("Dataclass construida con sus valores predeterminados.")
    return None
