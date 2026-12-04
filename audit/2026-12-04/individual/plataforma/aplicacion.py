"""Exercise real application bootstrap, lifecycle and container behavior."""

from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import chdir, redirect_stdout
import os, inspect, asyncio, runpy, json, io

ROOT = Path(__file__).parent
extras = runpy.run_path(str(ROOT / "componentes.py"), run_name="platform_extra_tools")
add = extras["add"]
out = extras["out"]
error = extras["error"]
aerror = extras["aerror"]
from orionis import Application
from orionis.foundation.contracts.application import IApplication
from orionis.foundation.config import options
from orionis.foundation.enums.lifespan import Lifespan
from orionis.foundation.enums.runtimes import Runtime
from orionis.foundation.directory import Directory
from orionis.foundation.contracts.directory import IDirectory
from orionis.console.base import BaseScheduler
from orionis.failure.base.handler import BaseExceptionHandler
from orionis.container.providers import ServiceProvider, DeferrableProvider
from orionis.container.facades.facade import Facade, ScopedFacade
from orionis.container.contracts.facade import IFacade
from orionis.container.exceptions.container import CircularDependencyException
from orionis.http.middleware import BaseMiddleware
from typing import get_args


class MyMiddleware(BaseMiddleware):
    async def handle(self, request, call_next):
        return await call_next(request)


class MySchedule(BaseScheduler):
    async def tasks(self, schedule):
        pass


class MyHandler(BaseExceptionHandler):
    pass


class MyProvider(ServiceProvider):
    events = []

    def register(self):
        type(self).events.append("register")

    async def boot(self):
        type(self).events.append("boot")


class Item:
    def label(self):
        return "sample"


class Fresh:
    pass


class Persistent:
    pass


class Scoped:
    pass


class Regular(Facade):
    @classmethod
    def getFacadeAccessor(cls):
        return Item


class Local(ScopedFacade):
    @classmethod
    def getFacadeAccessor(cls):
        return "items-local"


class Needs:
    def __init__(self, item: Item):
        self.item = item


def consumer(item: Item):
    return item.label()


def appmark(names, msg):
    for name in names.split():
        for m, c in [
            ("application", "Application"),
            ("contracts.application", "IApplication"),
        ]:
            if name != "class":
                if hasattr(IApplication, name):
                    assert list(
                        inspect.signature(
                            getattr(IApplication, name).fget
                            if isinstance(getattr(IApplication, name), property)
                            else getattr(IApplication, name)
                        ).parameters
                    ) == list(
                        inspect.signature(
                            getattr(Application, name).fget
                            if isinstance(getattr(Application, name), property)
                            else getattr(Application, name)
                        ).parameters
                    ), name
                sym = "orionis.foundation." + m + "." + c + "." + name
            else:
                sym = "orionis.foundation." + m + "." + c
            add(sym, msg)


def record(prefix, names, msg):
    for n in names.split():
        add(prefix if n == "class" else prefix + "." + n, msg)


async def run():
    td = Path.cwd()
    (td / ".env").write_text("APP_NAME=blog\n", "utf8")
    (td / "routes").mkdir()
    (td / "routes" / "audit.py").write_text("", "utf8")
    app = Application(base_path=td)
    assert (
        isinstance(app, IApplication)
        and app.basePath == td
        and app.startAt > 0
        and app.entryPoint is None
        and not app.isCreated
        and not app.isBooted
    )
    appmark(
        "class basePath startAt entryPoint",
        "Instancia Application compatible con IApplication, raíz temporal exacta, marca temporal positiva y entryPoint inicialmente None.",
    )
    assert (
        app.compile(
            path="store/cache", invalidation_paths=["routes", "routes/audit.py"]
        )
        is None
    )
    assert app.compiled and app.compiledPath == td / "store/cache"
    assert (
        td / "routes" in app.compiledInvalidationPathsDirs
        and td / "routes/audit.py" in app.compiledInvalidationPathsFiles
    )
    appmark(
        "compile compiled compiledPath compiledInvalidationPathsDirs compiledInvalidationPathsFiles",
        "compile devolvió None y activó compilación; se verificaron el directorio de caché y listas independientes de archivo y directorio de invalidación.",
    )
    chosen = {
        "App": ("app", "name", "docs-fixture"),
        "Auth": ("auth", "default", "session"),
        "Mcp": ("mcp", "default_page_size", 15),
        "Cache": ("cache", "prefix", "platform_"),
        "Http": ("http", "monitor_disconnects", True),
        "HttpClient": ("http_client", "max_pending", 43),
        "Database": ("database", "default", "sqlite"),
        "Filesystems": ("filesystems", "default", "local"),
        "Logging": ("logging", "queue_capacity", 123),
        "Mail": ("mail", "default", "file"),
        "Queue": ("queue", "default", "sync"),
        "Session": ("session", "cookie", "fixturecookie"),
        "Testing": ("testing", "cache_results", False),
    }
    for suffix, (sec, k, v) in chosen.items():
        assert getattr(app, "withConfig" + suffix)(**{k: v}) is app
    assert app.withConfigPaths(app_models="models-local") is app
    assert app.withRouting(api="routes/audit.py", health="/health-fixture") is app
    assert (
        app.withExceptionHandler(MyHandler) is app
        and app.withProviders(MyProvider) is app
        and app.withScheduler(MySchedule) is app
        and app.withMiddleware(MyMiddleware) is app
    )
    calls = []

    def cli_start():
        calls.append("boot")

    assert app.on(Lifespan.STARTUP, cli_start, runtime=Runtime.CLI) is app
    assert app.create() is app and app.isCreated
    for suffix, (sec, k, v) in chosen.items():
        actual = app.config(f"{sec}.{k}")
        assert actual == v, (suffix, actual, v)
        appmark(
            "withConfig" + suffix,
            f"El setter devolvió la misma aplicación y app.config({sec}.{k}) conservó el valor explícito {v!r} tras create().",
        )
    assert app.path("app_models") == td / "models-local"
    appmark(
        "withConfigPaths path",
        "withConfigPaths devolvió Self y cambió la ruta app_models a models-local bajo la raíz temporal.",
    )
    d = Directory(app)
    assert (
        isinstance(d, IDirectory)
        and d.appModels() == td / "models-local"
        and d.root() == td
    )
    for sy in (
        "orionis.foundation.directory.Directory",
        "orionis.foundation.contracts.directory.IDirectory",
    ):
        add(
            sy,
            "Directory(app) implementa IDirectory: root() devolvió la raíz y appModels() respetó la modificación del directorio.",
        )
    assert (
        len(get_args(options.CorePathName.__value__)) == 46
        and "app_models" in get_args(options.CorePathName.__value__)
        and set(get_args(options.PathOverride.__value__)) == {str, Path, type(None)}
    )
    for n in ("CorePathName", "PathOverride"):
        add(
            "orionis.foundation.config.options." + n,
            "Se evaluó el alias en Python 3.14: 46 claves de directorio o la unión str/Path/None. Una ruta personalizada se resolvió mediante app.path.",
        )
    assert app.routeHealthCheck == "/health-fixture" and [
        Path(p) for p in app.routingPaths("api")
    ] == [td / "routes/audit.py"]
    appmark(
        "withRouting routeHealthCheck routingPaths",
        "La ruta de salud personalizada se conservó y la entrada api se resolvió al archivo temporal esperado.",
    )
    assert (
        MyMiddleware in app.getMiddleware()
        and isinstance(await app.getScheduler(), MySchedule)
        and isinstance(await app.getExceptionHandler(), MyHandler)
    )
    assert isinstance(await app.build(MyProvider), MyProvider)
    appmark(
        "getMiddleware getExceptionHandler withMiddleware withExceptionHandler getScheduler withScheduler",
        "Se configuraron clases de middleware, handler, scheduler y provider antes de create(); se recuperaron y verificaron los tipos concretos.",
    )
    assert (
        not app.underMaintenance()
        and not app.isProduction()
        and app.isDebug() == app.config("app.debug")
    )
    appmark(
        "isDebug isProduction underMaintenance",
        "El proyecto de desarrollo tenía isProduction y underMaintenance falsos. isDebug coincidió con app.config(app.debug).",
    )
    app.config("app.name", "runtime-only")
    assert app.config("app.name") == "runtime-only"
    app.resetRuntimeConfig()
    assert app.config("app.name") == "docs-fixture"
    appmark(
        "config resetRuntimeConfig",
        "Un override temporal de app.name fue visible y resetRuntimeConfig restauró el nombre definido en bootstrap.",
    )
    assert not app.isHttpReady
    await app.boot()
    assert MyProvider.events == ["register", "boot"], MyProvider.events
    appmark(
        "withProviders",
        "withProviders devolvió Self. Tras create() y boot(), el proveedor explícito registró exactamente una llamada a register y una a boot, en ese orden.",
    )
    assert app.isBooted and app.areProvidersBooted and not app.isHttpReady
    appmark(
        "isCreated create isBooted areProvidersBooted isHttpReady boot",
        "create y boot completaron las fases del proyecto headless; isCreated/isBooted y areProvidersBooted fueron verdaderos, isHttpReady permaneció falso sin kernel HTTP.",
    )
    await container(app)
    with redirect_stdout(io.StringIO()):
        rc = await app.handleCommand(["reactor", "list"])
    assert rc == 0 and "boot" in calls
    appmark(
        "handleCommand on",
        "El comando list terminó con 0 y ejecutó el callback registrado con on para el arranque CLI.",
    )
    assert (
        Lifespan.STARTUP.value == "lifespan.startup"
        and Lifespan.SHUTDOWN.value == "lifespan.shutdown"
    )
    assert {v.value for v in Runtime} == {"http", "cli"}
    for sy in ("lifespan.Lifespan", "runtimes.Runtime"):
        add(
            "orionis.foundation.enums." + sy,
            "Se comprobaron los valores del enum y el registro de un callback exclusivo de CLI en la aplicación temporal.",
        )
    assert await app.aclose() is None
    appmark(
        "aclose",
        "aclose devolvió None después de liberar el propietario headless del proyecto.",
    )


async def container(app):
    base = "orionis.container."
    obj = Item()
    app.instance(Item, obj, alias="testing-item")
    assert await app.make("testing-item") is obj
    app.transient(Fresh, Fresh)
    assert await app.make(Fresh) is not await app.make(Fresh)
    app.singleton(Persistent, Persistent)
    assert await app.make(Persistent) is await app.make(Persistent)
    app.scoped(Scoped, Scoped)
    assert app.getCurrentScope() is None
    async with app.beginScope() as scope:
        assert app.getCurrentScope() is scope and await app.make(
            Scoped
        ) is await app.make(Scoped)
        scope["items-local"] = obj
        assert (
            Local.scopedInstance() is obj
            and await Local.resolve() is obj
            and await Local.pin() is None
            and Local.unpin() is None
        )
    await aerror(Local.resolve, RuntimeError)
    assert (
        (await app.build(Needs)).item is obj
        and await app.invoke(consumer) == "sample"
        and await app.call(obj, "label") == "sample"
    )
    record(
        base + "container.Container",
        "class instance transient singleton scoped getCurrentScope build invoke call",
        "Se comprobaron la identidad de instance/singleton, dos instancias transient y la identidad scoped dentro de su ámbito. build, invoke y call resolvieron el servicio Item y devolvieron el resultado esperado.",
    )
    assert (
        Regular.getFacadeAccessor() is Item
        and await Regular.resolve() is obj
        and await Regular.pin() is None
    )
    assert Regular.label() == "sample"
    assert Regular.unpin() is None
    error(Facade.getFacadeAccessor, NotImplementedError)
    record(
        base + "facades.facade.Facade",
        "class resolve pin unpin getFacadeAccessor",
        "La fachada personalizada resolvió el Item registrado, se fijó para la llamada síncrona y se liberó. La base requiere implementar getFacadeAccessor.",
    )
    assert set(IFacade.__abstractmethods__) == {
        "getFacadeAccessor",
        "resolve",
        "pin",
        "unpin",
    }
    record(
        base + "contracts.facade.IFacade",
        "class resolve pin unpin getFacadeAccessor",
        "Se cotejó el comportamiento de una implementación de la interfaz por método. La fachada concreta resolvió, fijó y liberó un servicio por su accessor; estas operaciones están declaradas en IFacade.",
    )
    record(
        base + "facades.facade.ScopedFacade",
        "class resolve scopedInstance pin unpin",
        "Dentro del scope se resolvió la identidad ligada al alias; pin y unpin retornaron None. Después de cerrar el scope resolve levantó RuntimeError.",
    )
    provider = ServiceProvider(app)
    assert (
        provider.register() is None
        and await provider.boot() is None
        and provider.app is app
    )
    record(
        base + "providers.service_provider.ServiceProvider",
        "class register boot",
        "ServiceProvider conservó su app; register() devolvió None y el hook boot() asíncrono completó sin efectos.",
    )
    error(DeferrableProvider.provides, NotImplementedError)
    record(
        base + "providers.deferrable_provider.DeferrableProvider",
        "class provides",
        "La implementación base requiere que la subclase declare las claves; provides() produjo NotImplementedError.",
    )

    class SelfDependent:
        pass

    SelfDependent.__init__ = lambda self, other: None
    SelfDependent.__init__.__annotations__ = {"other": SelfDependent}
    await aerror(lambda: app.build(SelfDependent), CircularDependencyException)
    add(
        base + "exceptions.container.CircularDependencyException",
        "El contenedor detectó la dependencia circular de un constructor y lanzó CircularDependencyException.",
    )


with TemporaryDirectory() as td, chdir(td):
    asyncio.run(run())
(Path(os.environ["ORIONIS_DOCS_PROBE_DIR"]) / "app-results.json").write_text(
    json.dumps(out, ensure_ascii=False), "utf8"
)
print("checked", len(out))
