"""Exercise the final operational entries with real local resources from the tagged release."""

import argparse
import asyncio
from contextlib import chdir
import csv
from dataclasses import FrozenInstanceError
from pathlib import Path
import secrets
import sys
from tempfile import TemporaryDirectory
import threading
from typing import ClassVar, get_type_hints
from unittest.mock import Mock
import warnings

from referencias import lines

AUDIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIT))
from repetir import check_origin


def run_rows(
    output, symbol, route, evidence, *terms, level="resultado local comprobado"
):
    refs = []
    for lang in ("en", "es"):
        page = lang + "/" + route
        ns = lines(page)
        start = ns.index("---", 1) + 1 if ns and ns[0] == "---" else 0
        line = next(
            (n for term in terms for n in range(start, len(ns)) if term in ns[n]), None
        )
        if line is None:
            raise ValueError((symbol, page, terms))
        refs.append(f"{page}:{line + 1}")
    output.append(("orionis." + symbol, level, evidence, *refs))


async def probe(root, core):
    from orionis import Application
    from orionis.console.args.argument import Argument
    from orionis.console.base.contracts.command import IBaseCommand
    from orionis.console.core.commands import CORE_COMMANDS
    from orionis.console.entities.task import Task
    from orionis.console.templates.stub import Stub
    from orionis.failure.base.handler import BaseExceptionHandler
    from orionis.failure.entities.context import FailureContext, FailureReceipt
    from orionis.failure.entities.handling import FailureHandling
    from orionis.logging.contracts.logger import ILogger
    from orionis.logging.handlers.rotating_handler_factory import RotatingHandlerFactory
    from orionis.support.concurrency import (
        BoundedExecutor,
        complete_on_cancel,
        threaded,
    )
    from orionis.support.inspirational.inspire import Inspire
    from orionis.support.types.dot_dict import DotDict
    from orionis.support.types.sentinel import MISSING
    from orionis.support.types.std import StdClass
    from orionis.support.types.stringable import Stringable

    output = []

    def record(symbol, route, evidence, *terms):
        run_rows(output, symbol, route, evidence, *terms)

    parser = argparse.ArgumentParser()
    Argument(name_or_flags="--amount", type_=int, default=3).addToParser(parser)
    assert (
        parser.parse_args([]).amount == 3
        and parser.parse_args(["--amount", "12"]).amount == 12
    )
    record(
        "console.args.argument.Argument.addToParser",
        "console/commands-and-arguments",
        "--amount ausente produjo 3 y --amount 12 produjo el entero 12 en argparse.",
        "addToParser",
    )

    hints = get_type_hints(IBaseCommand, localns={"Argument": Argument})
    for key in ("description", "signature"):
        assert hints[key] == ClassVar[str]
        command = next(
            c for c in CORE_COMMANDS if c.signature == "make:console-command"
        )
        assert (
            issubclass(command, IBaseCommand)
            and isinstance(getattr(command, key), str)
            and getattr(command, key)
        )
        record(
            "console.base.contracts.command.IBaseCommand." + key,
            "console/creating-commands",
            f"ClassVar[str] en el contrato. El comando registrado {command.__name__} expone {key}={getattr(command, key)!r}.",
            "    " + key + " =",
        )
    first, second = (
        Task(signature="audit", args=None),
        Task(signature="audit", args=None),
    )
    assert first.kwargs == second.kwargs == {}
    first.kwargs["count"] = 1
    assert second.kwargs == {}
    record(
        "console.entities.task.Task.kwargs",
        "console/scheduler-frequencies",
        "Dos Task con args=None recibieron diccionarios vacíos independientes.",
        "| `kwargs` |",
    )
    stub = Stub(
        "console_command",
        "sample",
        postfix="Command",
        replacements={
            "signature_literal": repr("app:sample"),
            "description_literal": repr("Audit sample."),
        },
    )
    rendered = stub.render()
    assert "class SampleCommand" in rendered and "app:sample" in rendered
    file = Path(stub.create(root))
    assert file.is_file() and file.read_text("utf-8") == rendered
    for member, term in (
        ("", "template = Stub("),
        (".create", "template.create("),
        (".render", ").render()"),
    ):
        record(
            "console.templates.stub.Stub" + member,
            "console/api-reference",
            "La plantilla console_command generó SampleCommand con app:sample. El archivo creado coincidió con render().",
            term,
        )

    fp = "exceptions/policies-and-reference"

    class IgnoreValue(BaseExceptionHandler):
        dont_catch = frozenset({ValueError})

    handler = IgnoreValue(None, None)
    err = ValueError("audit", 5)
    for name in ("handleCLI", "handleHTTP"):
        sink = Mock()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            assert await getattr(handler, name)(err, sink) is None
            assert any(
                w.category is DeprecationWarning and name in str(w.message)
                for w in caught
            )
        assert not sink.mock_calls
        record(
            "failure.base.handler.BaseExceptionHandler." + name,
            fp,
            f"{name} con un ValueError ignorado emitió DeprecationWarning, devolvió None y no usó el destino.",
            name + "(",
        )
    try:
        raise err
    except ValueError as raised:
        item = handler.toThrowable(raised)
        assert (
            item.message == str(raised)
            and item.args == ("audit", "5")
            and item.traceback is raised.__traceback__
        )
    record(
        "failure.base.handler.BaseExceptionHandler.toThrowable",
        fp,
        "ValueError('audit',5) produjo dos argumentos de texto, el mensaje de Python y el mismo traceback.",
        "BaseExceptionHandler.toThrowable()",
    )
    ctx = FailureContext(metadata={"token": "example", "count": 4})
    assert dict(ctx.metadata) == {"token": "[REDACTED]", "count": 4}
    record(
        "failure.entities.context.FailureContext.metadata",
        fp,
        "El contexto ocultó token y conservó el contador escalar.",
        "- `FailureContext`",
    )
    assert (
        ctx.reporting_allowed
        and not FailureContext(reporting_allowed=False).reporting_allowed
    )
    assert (
        await handler.handleFailure(
            RuntimeError(), FailureContext(reporting_allowed=False)
        )
    ).logging is None
    assert (await handler.handleFailure(RuntimeError(), ctx)).logging is not None
    record(
        "failure.entities.context.FailureContext.reporting_allowed",
        fp,
        "El plan base incluyó logging con el permiso por defecto y lo omitió al pasar False.",
        "context.reporting_allowed=False",
    )
    receipt = FailureReceipt(event_id="audit")
    assert receipt.event_id == "audit" and not any(
        (receipt.delivered, receipt.reported, receipt.duplicate, receipt.degraded)
    )
    try:
        receipt.event_id = "changed"
    except FrozenInstanceError:
        pass
    else:
        raise AssertionError("mutable receipt")
    record(
        "failure.entities.context.FailureReceipt",
        fp,
        "Recibo inmutable con event_id='audit' y cuatro indicadores inicialmente False.",
        "- `FailureReceipt`",
    )
    effects = []

    async def log():
        effects.append("logged")

    plan = FailureHandling(logging=log)
    await asyncio.gather(plan.complete(), plan.complete())
    assert effects == ["logged"] and plan.reported
    record(
        "failure.entities.handling.FailureHandling.complete",
        fp,
        "Dos consumidores concurrentes de complete() ejecutaron logging una vez y dejaron reported=True.",
        "complete()",
    )
    assert not plan.degraded and FailureHandling(degraded=True).degraded
    record(
        "failure.entities.handling.FailureHandling.degraded",
        fp,
        "El constructor admite degraded=True y el plan ordinario conserva False tras el logging.",
        "`reported`, `degraded`",
    )

    app = Application(base_path=root)
    app.withConfigApp(key=secrets.token_bytes(32), cipher="AES-256-GCM")
    app.create()
    await app.boot()
    try:
        logger = await app.make(ILogger)
        assert logger.name == logger.getLogger().name == "__orionis__"
        record(
            "logging.contracts.logger.ILogger.name",
            "logging/rotation-and-lifecycle",
            "El nombre del servicio resuelto y el logging.Logger subyacente fue __orionis__.",
            "`__orionis__`",
        )
        cipher = Stringable("prueba á").encrypt()
        assert (
            isinstance(cipher, str)
            and cipher != "prueba á"
            and Stringable(cipher).decrypt() == "prueba á"
        )
        for member in ("encrypt", "decrypt"):
            record(
                "support.types.stringable.Stringable." + member,
                "utilities/helpers/stringable",
                "Con aplicación y clave AES-256-GCM efímeras, se cifró y recuperó el texto Unicode original.",
                member + "()",
            )
    finally:
        await app.aclose()
    from logging import FileHandler, LogRecord, INFO

    target = root / "rotate" / "test.log"
    handler = RotatingHandlerFactory.createHandler(
        "stack", {"path": str(target), "level": INFO}, str(root)
    )
    try:
        assert isinstance(handler, FileHandler) and not target.exists()
        handler.emit(LogRecord("audit", INFO, __file__, 1, "line-audit", (), None))
        assert "line-audit" in target.read_text("utf-8")
        assert (
            RotatingHandlerFactory.createHandler("unsupported", {}, str(root)) is None
        )
    finally:
        handler.close()
    for member in ("", ".createHandler"):
        record(
            "logging.handlers.rotating_handler_factory.RotatingHandlerFactory" + member,
            "logging/rotation-and-lifecycle",
            "stack produjo FileHandler diferido y se leyó el registro en disco. Un canal desconocido devolvió None.",
            "RotatingHandlerFactory.createHandler(",
        )

    util = "utilities/helpers/concurrency"
    for shutdown in ("aclose", "close"):
        pool = BoundedExecutor(1, max_pending=0)
        assert await pool.run(sum, [3, 4]) == 7
        if shutdown == "aclose":
            await pool.aclose()
        else:
            pool.close()
        try:
            await pool.run(sum, [3, 4])
        except RuntimeError as e:
            assert "closed" in str(e).lower()
        else:
            raise AssertionError("pool accepted submission after close")
        record(
            "support.concurrency.BoundedExecutor." + shutdown,
            util,
            f"El pool aceptó una tarea antes de {shutdown} y rechazó la siguiente con RuntimeError tras el cierre.",
            "async aclose()" if shutdown == "aclose" else "close() -> None",
        )
    record(
        "support.concurrency.BoundedExecutor.run",
        util,
        "El executor ejecutó sum([3,4]) y el await devolvió 7.",
        "pool.run(",
    )
    ready, release, cancelled = asyncio.Event(), asyncio.Event(), asyncio.Event()

    async def child():
        ready.set()
        await release.wait()

    task = asyncio.create_task(complete_on_cancel(child(), on_cancel=cancelled.set))
    await ready.wait()
    task.cancel()
    await asyncio.wait_for(cancelled.wait(), 3)
    assert not task.done()
    release.set()
    try:
        await task
    except asyncio.CancelledError:
        pass
    else:
        raise AssertionError("caller cancellation was lost")
    record(
        "support.concurrency.complete_on_cancel",
        util,
        "La cancelación invocó on_cancel y esperó la liberación del hijo antes de propagar CancelledError.",
        "await complete_on_cancel(",
    )

    @threaded
    def worker():
        return threading.get_ident()

    assert await worker() != threading.get_ident()
    record(
        "support.concurrency.threaded",
        util,
        "El callback decorado devolvió desde un hilo distinto al del bucle.",
        "`@threaded`",
    )
    console = Mock()
    assert Inspire([{"quote": "Sample", "author": "Audit"}]).printQuote(console) is None
    console.writeLine.assert_called_once_with('"Sample" - Audit')
    record(
        "support.inspirational.inspire.Inspire.printQuote",
        "utilities/extensions/runtime-utilities",
        "Con una sola cita se recibió exactamente la línea esperada en writeLine y el retorno fue None.",
        "printQuote(console)",
    )
    obj = DotDict({"inner": {"items_a": [1]}})
    copied = obj.copy()
    copied.inner.items_a.append(2)
    assert obj.inner.items_a == [1] and copied.inner.items_a == [1, 2]
    record(
        "support.types.dot_dict.DotDict.copy",
        "utilities/helpers/dot-dict",
        "Modificar la lista anidada de la copia no alteró el original.",
        "copy()",
    )
    assert MISSING is not None and not MISSING and repr(MISSING) == "<MISSING>"
    record(
        "support.types.sentinel.MISSING",
        "utilities/extensions/runtime-utilities",
        "El singleton es distinto de None, es falso en contexto booleano y su repr es <MISSING>.",
        "`<MISSING>`",
    )
    assert (
        isinstance(StdClass.RESERVED, frozenset)
        and {"update", "toDict", "RESERVED"} <= StdClass.RESERVED
    )
    try:
        StdClass.fromDict({"toDict": 5})
    except ValueError:
        pass
    else:
        raise AssertionError("reserved method name accepted")
    record(
        "support.types.std.StdClass.RESERVED",
        "utilities/helpers/std-class",
        "El frozenset incluye update, toDict y RESERVED. fromDict rechazó toDict con ValueError.",
        "StdClass.RESERVED",
    )

    with (AUDIT / "individual/casos-del-tag.tsv").open(encoding="utf-8") as f:
        traces = list(csv.DictReader(f, delimiter="\t"))
    source = (core / "tests/test/clients/test_mcp.py").read_text("utf-8").splitlines()
    cases = [
        (
            "test.cases.case.TestCase.mcp",
            "testCompiledServerAndExplicitOptionsAreReused",
            67,
            "assertIsInstance(client, McpTestClient)",
            "self.mcp(",
            "El cliente conservó app, servidor compilado y configuración por identidad.",
        ),
        (
            "test.clients.mcp.McpTestClient.tool",
            "testCompiledServerAndExplicitOptionsAreReused",
            74,
            'assertTextContains("native test response")',
            "client.tool(",
            "La respuesta de echo pasó assertOk y el texto coincidió.",
        ),
        (
            "test.clients.mcp.McpTestClient.request",
            "testRequestsPreserveIdsAndValidateMetadata",
            88,
            '["id"], "exchange"',
            "client.request(",
            "El resultado conservó el identificador exchange y la versión JSON-RPC 2.0.",
        ),
        (
            "test.clients.mcp.McpTestClient.stream",
            "testClientsIsolateSubscriptionsAndRestoreParentScope",
            128,
            "listenerCount, 0",
            "client.stream(",
            "Se observó el acuse de suscripción, aislamiento de clientes y cero escuchas al cerrar.",
        ),
    ]
    for key, case, line, expected, term, description in cases:
        witness = next(
            w
            for w in traces
            if w["símbolo"] == "orionis." + key
            and w["caso_aprobado"].endswith("." + case)
        )
        assert expected in source[line - 1]
        proof = f"{witness['caso_aprobado']} aprobado. Llamada en {witness['línea']}, aserción en tests/test/clients/test_mcp.py:{line}. {description}"
        run_rows(
            output,
            key,
            "mcp/testing",
            proof,
            term,
            level="resultado comprobado en prueba del tag",
        )
    return output


if __name__ == "__main__":
    core = check_origin(Path(sys.argv[1]).resolve())
    with TemporaryDirectory() as workspace, chdir(workspace):
        rows = asyncio.run(probe(Path(workspace), core))
    assert len({r[0] for r in rows}) == 33
    with (AUDIT / "individual/limites-operacion.tsv").open(
        "w", encoding="utf-8", newline=""
    ) as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(("símbolo", "nivel", "evidencia", "en", "es"))
        writer.writerows(sorted(rows))
    print(len(rows), "operational checks")
