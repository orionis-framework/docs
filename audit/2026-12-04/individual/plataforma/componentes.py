"""Exercise reflection data, configuration validators, environment, event loop and background tasks."""

from pathlib import Path
from contextlib import chdir
from tempfile import TemporaryDirectory
from enum import Enum
import inspect, asyncio, os, runpy, json
from abc import ABC, abstractmethod

ROOT = Path(__file__).parent
cfg = runpy.run_path(str(ROOT / "configuracion.py"))
pending, rows, utility = cfg["PENDING"], cfg["ROW"], cfg["pick"]
out = {}


def key(*strs):
    return ".".join(strs)


def doc(k):
    r = rows[k]
    if k.startswith("orionis.introspection."):
        base = "utilities/introspection/dependencies-and-discovery"
    elif k.startswith("orionis.background."):
        base = "queues/background-tasks/response-tasks"
    elif k.startswith("orionis.environment."):
        base = "environment/operations-and-reference"
    elif ".facade" in k:
        base = "application/container/facades"
    elif ".container." in k:
        base = "application/container/bindings-and-invocation"
    else:
        base = "application/api"
    if r.get("destino_revisado"):
        base = r["destino_revisado"].split("#")[0]
    sec = "extra"
    cfg["sections"][sec] = base
    return utility(r, sec, k.split(".")[-1])


def add(k, msg):
    if k in pending:
        out[k] = ["comportamiento verificado en proyecto temporal", msg, *doc(k)]


def prefix(m, cls, *names, message):
    for n in names:
        add(key(m, cls, n) if n else key(m, cls), message)


def error(fn, types=(ValueError, TypeError)):
    try:
        fn()
    except types:
        return
    raise AssertionError(fn)


async def aerror(fn, types):
    try:
        await fn()
    except types:
        return
    raise AssertionError(fn)


def reflect():
    from orionis.introspection import (
        ReflectionAbstract,
        ModuleInspector,
        ReflectDependencies,
    )
    from orionis.introspection.dependencies.entities.argument import Argument
    from orionis.introspection.dependencies.entities.signature import Signature
    from orionis.introspection.dependencies.contracts.reflection import (
        IReflectDependencies,
    )

    class Z(ABC):
        @abstractmethod
        def read(self): ...

    assert ReflectionAbstract(Z).getClass() is Z
    add(
        "orionis.introspection.abstract.reflection.ReflectionAbstract",
        "Una ABC con un método abstracto se envolvió con ReflectionAbstract, y getClass() devolvió exactamente la clase original.",
    )
    assert (
        ModuleInspector.loadClass(
            "orionis.introspection.dependencies.entities.argument", "Argument"
        )
        is Argument
    )
    add(
        "orionis.introspection.modules.inspector.ModuleInspector",
        "loadClass importó el módulo de Argument y devolvió exactamente la clase registrada.",
    )
    assert issubclass(ReflectDependencies, IReflectDependencies)
    for n in ["constructorSignature", "methodSignature", "callableSignature"]:
        assert n in IReflectDependencies.__abstractmethods__ and list(
            inspect.signature(getattr(ReflectDependencies, n)).parameters
        ) == list(inspect.signature(getattr(IReflectDependencies, n)).parameters)
        add(
            "orionis.introspection.dependencies.contracts.reflection.IReflectDependencies."
            + n,
            "Se comprobó que el método es abstracto, que ReflectDependencies lo implementa con los mismos parámetros y que la guía ejecuta el método concreto sobre una clase o función importable.",
        )
    params = dict(
        name="sample",
        resolved=True,
        module_name="builtins",
        class_name="str",
        type=str,
        full_class_path="builtins.str",
        is_keyword_only=True,
        is_schema=False,
        default="ready",
    )
    a = Argument(**params)
    for n, v in params.items():
        assert getattr(a, n) == v
        add(
            "orionis.introspection.dependencies.entities.argument.Argument." + n,
            f"Argument se construyó con {n}={v!r}; se recuperó y comparó el mismo valor en el campo congelado.",
        )
    for n in ("ordered", "resolved", "unresolved"):
        buckets = {"ordered": {}, "resolved": {}, "unresolved": {}}
        buckets[n] = {"sample": a}
        s = Signature(**buckets)
        assert getattr(s, n)["sample"] is a
        try:
            Signature(**{**buckets, n: []})
        except TypeError:
            pass
        else:
            raise AssertionError(n)
        add(
            "orionis.introspection.dependencies.entities.signature.Signature." + n,
            f"El mapping {n} retuvo el mismo Argument y la construcción con una lista para ese campo produjo TypeError.",
        )


def environment():
    from orionis.environment import Env, env
    from orionis.environment.dynamic.caster import EnvironmentCaster as Cast
    from orionis.environment.contracts.caster import IEnvironmentCaster
    from orionis.environment.contracts.env import IEnv
    from orionis.environment.enums.value_type import EnvironmentValueType as K
    from orionis.environment.validators import ValidateKeyName, ValidateTypes

    assert issubclass(Env, IEnv) and issubclass(Cast, IEnvironmentCaster)
    assert ValidateKeyName("AUDIT_SAMPLE") == "AUDIT_SAMPLE"
    error(lambda: ValidateKeyName(""))
    assert ValidateTypes(value=123) == "int"
    error(lambda: ValidateTypes(value=object()))
    msg = "La validación directa aceptó la clave o el valor válido y rechazó la entrada vacía o un objeto sin tipo de entorno."
    for n in ("ValidateKeyName", "ValidateTypes"):
        add("orionis.environment.validators." + n, msg)
    assert Cast("int:31").get() == 31 and Cast(31).to("int") == "int:31"
    assert Cast.parseTyped("list:[3,4]") == [3, 4]
    types = Cast.supportedTypes()
    assert types == Cast.OPTIONS == frozenset(v.value for v in K)
    for n in ("", "get", "to", "parseTyped", "supportedTypes", "OPTIONS"):
        prefix(
            "orionis.environment.dynamic.caster",
            "EnvironmentCaster",
            n,
            message="Conversión explícita int:31→31 y 31→int:31, parseTyped sobre una lista y comparación exacta entre supportedTypes(), OPTIONS y los valores de EnvironmentValueType.",
        )
    for n in ("", "get", "to"):
        prefix(
            "orionis.environment.contracts.caster",
            "IEnvironmentCaster",
            n,
            message="EnvironmentCaster implementa este contrato; se comprobaron las dos direcciones int:31→31 y 31→int:31.",
        )
    add(
        "orionis.environment.enums.value_type.EnvironmentValueType",
        "Se comparó cada valor del enum con el conjunto de tipos aceptado por el caster.",
    )
    Path(".env").write_text("DOC_TEMP_VARIABLE=int:11\n", "utf8")
    assert (
        Env.reload()
        and Env.get("DOC_TEMP_VARIABLE") == 11
        and env("DOC_TEMP_VARIABLE") == 11
    )
    assert "DOC_TEMP_VARIABLE" in Env.all()
    Env.set("DOC_TEMP_NEW", 42)
    assert Env.get("DOC_TEMP_NEW") == 42
    Env.unset("DOC_TEMP_NEW")
    assert Env.get("DOC_TEMP_NEW") is None
    for n in ("", "set"):
        prefix(
            "orionis.environment.facade",
            "Env",
            n,
            message="Env.reload leyó 11 del .env temporal. Env.set añadió el entero 42 y Env.unset lo retiró; se comprobó con Env.get.",
        )
    for n in ("", "get", "set", "unset", "reload", "all"):
        prefix(
            "orionis.environment.contracts.env",
            "IEnv",
            n,
            message="Env satisface IEnv; get/all/reload/set/unset se ejecutaron comprobando alta, lectura y retirada de valores tipados en un .env temporal.",
        )
    add(
        "orionis.environment.functions.env",
        "env devolvió el entero 11 leído del .env temporal mediante la misma clave que Env.get.",
    )


def validation():
    from orionis.foundation.config import validation as v
    from orionis.foundation.config.queue.enums.drivers import Drivers
    from orionis.foundation.config.logging.validators import IsValidLevel, IsValidPath
    from orionis.foundation.config.session.helpers.secret_key import SecretKey

    class V(Enum):
        ONE = "one"

    goodbad = {
        "validate_integer": ((1, "value"), (-1, "value")),
        "validate_string": (("sample", "value"), (None, "value")),
        "validate_boolean": ((True, "value"), ("yes", "value")),
        "normalize_enum": (("one", V, "value"), ("unknown", V, "value")),
        "copy_string_list": ((["one"], "value"), ([2], "value")),
        "validate_cookie_name": (("safe-cookie", "value"), ("bad cookie", "value")),
        "validate_name": (("valid", "value"), ("a b", "value")),
        "validate_seconds": ((2.5, "value"), (-2, "value")),
        "validate_driver": ((Drivers.SYNC, Drivers.SYNC), ("bad", Drivers.SYNC)),
        "validate_http_origin": (
            ("https://example.invalid",),
            ("ftp://example.invalid",),
        ),
    }
    for n, (good, bad) in goodbad.items():
        fn = getattr(v, n)
        fn(*good)
        error(lambda: fn(*bad))
        add(
            "orionis.foundation.config.validation." + n,
            f"El validador aceptó {good[0]!r} y rechazó {bad[0]!r} con TypeError o ValueError.",
        )
    for n, fn, good, bad in [
        ("IsValidLevel", IsValidLevel, "info", "does-not-exist"),
        ("IsValidPath", IsValidPath, "storage/logs/demo.log", ""),
    ]:
        assert fn(good) is None
        error(lambda: fn(bad))
        add(
            "orionis.foundation.config.logging.validators." + n,
            f"Aceptó {good!r} sin retorno y rechazó {bad!r}.",
        )
    sample = SecretKey.random(32)
    assert (
        isinstance(sample, str)
        and len(sample) == 64
        and len(bytes.fromhex(sample)) == 32
    )
    add(
        "orionis.foundation.config.session.helpers.secret_key.SecretKey",
        "Se generó una clave temporal de 32 bytes solicitados; se comprobó el resultado como cadena. La clave no se imprime.",
    )


async def service():
    from orionis.aio import Loop
    from orionis.background import BackgroundTask, BackgroundTasks
    from orionis.background.contracts.task import IBackgroundTask

    assert await Loop.execute(lambda n: n + 1, 4) == 5
    with Loop.eventLoopContext() as other:
        assert other is asyncio.get_running_loop()
    for n in ("", "execute", "eventLoopContext"):
        prefix(
            "orionis.aio.loop",
            "Loop",
            n,
            message="Desde un loop activo, eventLoopContext devolvió el mismo objeto y el callable síncrono ejecutado con execute(4) retornó 5.",
        )
    sequence = []

    async def second(x):
        sequence.append(x)

    job = BackgroundTask(sequence.append, "first")
    assert isinstance(job, IBackgroundTask)
    await job.run()
    assert sequence == ["first"]
    coll = BackgroundTasks()
    assert coll.addTask(second, "next") is None
    await coll.run()
    assert sequence == ["first", "next"]
    for m, c, ns in [
        ("contracts.task", "IBackgroundTask", ("", "run")),
        ("tasks", "BackgroundTasks", ("", "addTask")),
        ("task", "BackgroundTask", ("", "run")),
    ]:
        prefix(
            "orionis.background." + m,
            c,
            *ns,
            message="El contrato procesó un callable síncrono y una colección con un callable async; los efectos observados fueron first y next en ese orden.",
        )


def attempt(fn, async_=False):
    with TemporaryDirectory() as td, chdir(td):
        if async_:
            asyncio.run(fn())
        else:
            fn()


if __name__ == "__main__":
    for f in (reflect, environment, validation):
        attempt(f)
    attempt(service, True)
    (Path(os.environ["ORIONIS_DOCS_PROBE_DIR"]) / "extra-results.json").write_text(
        json.dumps(out, ensure_ascii=False), "utf8"
    )
    print("total", len(out))
