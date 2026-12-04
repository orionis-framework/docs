"""Verify accessor resolution and forward the typed facade calls to signature-checked service doubles."""

import ast
import asyncio
from annotationlib import Format
from contextlib import AsyncExitStack, chdir
import csv
from functools import lru_cache
from importlib import import_module
import inspect
import re
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, Mock, patch

from referencias import locate, lines

AUDIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIT))
from repetir import check_origin

AREAS = dict(
    Application="application",
    Auth="authentication",
    Cache="cache",
    Catch="exceptions",
    Crypt="cryptography",
    DB="database orm",
    Debug="utilities",
    Hash="cryptography",
    Http="http-client",
    Lang="localization",
    Log="logging",
    Mail="mail",
    Mcp="mcp",
    MCP="mcp",
    Queue="queues",
    Reactor="console",
    Realtime="realtime",
    Route="http realtime",
    Schedule="console",
    Schema="database",
    Session="sessions",
    Storage="storage",
    Test="testing",
    View="views",
    DateTime="utilities",
)


@lru_cache(maxsize=None)
def stub_info(file, owner):
    module = ast.parse(file.read_text("utf-8"))
    cls = next(
        n for n in module.body if isinstance(n, ast.ClassDef) and n.name == owner
    )
    names = {
        a.asname or a.name: (n.module, a.name)
        for n in module.body
        if isinstance(n, ast.ImportFrom)
        for a in n.names
    }
    methods = {
        n.name: n
        for n in cls.body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    annotation = methods["resolve"].returns if "resolve" in methods else None
    contract = None
    if isinstance(annotation, ast.Name) and annotation.id in names:
        pkg, name = names[annotation.id]
        contract = getattr(import_module(pkg), name)
    return contract, methods


def sample(fn):
    args = fn.args
    pos = [*args.posonlyargs, *args.args]
    if pos and pos[0].arg in {"self", "cls"}:
        pos = pos[1:]
    return [object() for _ in pos], {a.arg: object() for a in args.kwonlyargs}


async def run(source, rows):
    from orionis import Application
    from orionis.container.facades.facade import ScopedFacade
    from orionis.container.context.manager import ScopeManager

    app = Application(base_path=Path.cwd())
    app.withConfigHttpClient(allowed_origins=["https://audit.example"])
    app.create()
    await app.boot()
    out, gaps = [], []
    try:
        for r in rows:
            key = r["símbolo"]
            mod = r["fuente"].split(":")[0].split(".py")[0].replace("/", ".")
            parts = key.removeprefix(mod + ".").split(".")
            owner, member = parts[0], parts[-1] if len(parts) > 1 else None
            areas = AREAS.get(owner, "").split()
            facade = getattr(import_module(mod), owner)
            stub = source / (mod.replace(".", "/") + ".pyi")
            refs = locate(r, areas, owner=owner)
            try:
                if owner == "DateTime":
                    value = facade.parse("2024-05-01")
                    assert value.year == 2024 and value.month == 5
                    proof = "DateTime.parse('2024-05-01') produjo año 2024 y mes 5 sin contenedor."
                else:
                    contract, methods = stub_info(stub, owner)
                    accessor = facade.getFacadeAccessor()
                    scoped = issubclass(facade, ScopedFacade)
                    async with AsyncExitStack() as stack:
                        if scoped:
                            scope = await stack.enter_async_context(ScopeManager())
                            service = Mock(spec=contract)
                            scope[accessor] = service
                            assert (
                                facade.scopedInstance() is service
                                and await facade.resolve() is service
                            )
                        else:
                            service = await facade.resolve()
                            if contract and not getattr(
                                contract, "_is_protocol", False
                            ):
                                assert isinstance(service, contract), (
                                    type(service),
                                    contract,
                                )
                        target = (
                            f"{type(service).__module__}.{type(service).__qualname__}"
                            if not scoped
                            else str(accessor)
                        )
                        if member in {
                            None,
                            "getFacadeAccessor",
                            "resolve",
                            "scopedInstance",
                        }:
                            proof = f"Resolución real por {accessor!s}; destino {target}. Se comprobó el tipo o la identidad del servicio del scope."
                        elif member in {"pin", "unpin"}:
                            await facade.pin()
                            facade.unpin()
                            proof = "Se ejercitó el ciclo pin/unpin con el servicio resuelto localmente."
                        else:
                            signature = methods[member]
                            args, kwargs = sample(signature)
                            declaring = contract if scoped else type(service)
                            declaration = inspect.getattr_static(
                                declaring, member, None
                            )
                            if isinstance(declaration, (classmethod, staticmethod)):
                                declaration = declaration.__func__
                            if isinstance(declaration, property):
                                assert (
                                    not args and not kwargs and declaration.fset is None
                                )
                                response = object()
                                receiver = type(
                                    "Receiver",
                                    (),
                                    {member: property(lambda self: response)},
                                )()
                                if scoped:
                                    scope[accessor] = receiver
                                else:
                                    stack.enter_context(
                                        patch.object(
                                            facade, "_pinned_instance", receiver
                                        )
                                    )
                                assert getattr(facade, member) is response
                                proof = f"{target}.{member} es propiedad sin setter. La lectura por fachada devolvió el marcador del servicio de prueba."
                            else:
                                if declaration is None and not scoped:
                                    declaration = getattr(service, member)
                                sig = inspect.signature(
                                    declaration, annotation_format=Format.STRING
                                )
                                before = (
                                    [object()]
                                    if next(iter(sig.parameters), None)
                                    in {"self", "cls"}
                                    else []
                                )
                                sig.bind(*before, *args, **kwargs)
                                response = object()
                                recorder = (
                                    AsyncMock(return_value=response)
                                    if isinstance(signature, ast.AsyncFunctionDef)
                                    else Mock(return_value=response)
                                )
                                handler = type("Receiver", (), {})()
                                setattr(handler, member, recorder)
                                if scoped:
                                    scope[accessor] = handler
                                else:
                                    stack.enter_context(
                                        patch.object(
                                            facade, "_pinned_instance", handler
                                        )
                                    )
                                got = getattr(facade, member)(*args, **kwargs)
                                if inspect.isawaitable(got):
                                    got = await got
                                assert got is response
                                recorder.assert_called_once_with(*args, **kwargs)
                                display = re.sub(r"<object object at 0x[0-9A-Fa-f]+>", "<object() del tag>", str(sig))
                                proof = f"Se enlazaron los argumentos del .pyi con {declaring.__name__}.{member}{display}; el doble recibió los mismos argumentos y devolvió el marcador por la fachada."
                if owner == "Http" and member in {
                    "get",
                    "query",
                    "head",
                    "options",
                    "post",
                    "put",
                    "patch",
                    "delete",
                    "send",
                }:
                    method = "GET" if member == "send" else member.upper()
                    url = "https://audit.example/items"
                    async with facade.fake(
                        {(method, url): facade.response(status=204)}
                    ) as fake:
                        if member == "query":
                            from orionis.http.client.exceptions import (
                                HttpRequestException,
                            )

                            try:
                                await facade.query(url)
                            except HttpRequestException as error:
                                assert "explicit body" in str(error)
                            else:
                                raise AssertionError("QUERY admitió un cuerpo ausente")
                            result = await facade.query(url, json={"available": True})
                            proof += " QUERY rechazó la omisión del cuerpo y aceptó el filtro JSON."
                        elif member == "send":
                            result = await facade.send(method, url)
                        else:
                            result = await getattr(facade, member)(url)
                        assert result.status() == 204
                        fake.assertSentCount(1)
                        fake.assertSent(
                            lambda request: (
                                request.method == method and request.url == url
                            )
                        )
                    proof += f" Con Http.fake, la llamada por URL absoluta produjo {method} {url} y se leyó el estado 204."
                if member in {
                    None,
                    "getFacadeAccessor",
                    "resolve",
                    "scopedInstance",
                    "pin",
                    "unpin",
                }:
                    page = "utilities/extensions/runtime-utilities"
                    label = "Mcp" if owner == "MCP" else owner
                    refs = tuple(
                        f"{lang}/{page}:"
                        + str(
                            next(
                                i
                                for i, t in enumerate(lines(lang + "/" + page), 1)
                                if t.startswith(
                                    ("| `" + label + "`", "| [`" + label + "`]")
                                )
                            )
                        )
                        for lang in ("en", "es")
                    )
                    if member:
                        proof += " La fila documental identifica el servicio. El mecanismo común se explica en application/container/facades."
                if len(refs) != 2:
                    raise ValueError("sin destino bilingüe específico")
                out.append(
                    (key, "resolución o despacho de fachada ejercitado", proof, *refs)
                )
            except Exception as e:
                gaps.append((key, f"{type(e).__name__}: {e}"))
    finally:
        await app.aclose()
    with (AUDIT / "individual/fachadas.tsv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("símbolo", "nivel", "evidencia", "en", "es"))
        w.writerows(out)
    print(f"{len(out)} certificados; {len(gaps)} para revisión")
    for k, g in gaps:
        print(k, g)
    if gaps:
        raise RuntimeError(f"{len(gaps)} fachadas sin evidencia completa")


if __name__ == "__main__":
    core = check_origin(Path(sys.argv[1]).resolve())
    with (AUDIT / "individual/pendientes-iniciales.tsv").open(encoding="utf-8") as f:
        subset = {
            r["símbolo"]
            for r in csv.DictReader(f, delimiter="\t")
            if r["símbolo"].startswith("orionis.support.facades.")
        }
    with (AUDIT / "elementos.tsv").open(encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f, delimiter="\t") if r["símbolo"] in subset]
    with TemporaryDirectory() as temp, chdir(temp):
        asyncio.run(run(core, rows))
