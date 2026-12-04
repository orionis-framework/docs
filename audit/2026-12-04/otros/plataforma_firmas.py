"""Resolve the public owner of each displayed call and compare its argument list to Orionis."""

import ast
from annotationlib import Format
from collections import defaultdict
import importlib
import inspect
from functools import cache
from dataclasses import _HAS_DEFAULT_FACTORY
import re
from typing import get_overloads

OWNERS = {
    "application/api": "Application",
    "application/async": "Loop",
    "application/bootstrap": "Application",
    "application/container/bindings-and-invocation": "Container",
    "application/container/scopes-and-concurrency": "Container",
    "environment/compiled-configuration": "Application",
    "cache/caching-values": "CacheRepository",
    "cache/locks": "CacheLock DatabaseCacheBackend",
    "console/api-reference": "KernelCLI Stub",
    "console/commands-and-arguments": "BaseCommand",
    "console/console-output": "Console",
    "console/interactive-input": "Console",
    "console/progress": "Console",
    "utilities/helpers/concurrency": "BoundedExecutor",
    "console/reactor-and-injection": "Reactor",
    "console/scheduler-execution": "Schedule",
    "console/scheduler-frequencies": "Task",
    "logging/writing-logs": "Logger",
    "logging/rotation-and-lifecycle": "SuffixResolver AdvancedRotatingFileHandler",
    "mail/api-reference": "MailComposer",
    "mail/sending-and-results": "PendingMail MailManager",
    "queues/workers": "Worker",
    "queues/failures-and-retries": "JobContext DatabaseFailedJobRepository",
    "storage/api-reference": "IStorageDriver",
    "utilities/introspection/concrete-classes": "ReflectionConcrete",
    "utilities/introspection/abstract-classes": "ReflectionAbstract",
    "utilities/introspection/dependencies-and-discovery": "ReflectDependencies",
}
FIXED = {
    "Application": "orionis.foundation.application",
    "Reactor": "orionis.console.core.reactor",
    "Task": "orionis.console.fluent.task",
    "Schedule": "orionis.console.tasks.schedule",
    "HelpCommand": "orionis.console.output.help_command",
    "Directory": "orionis.foundation.directory",
    "Command": "orionis.console.entities.command",
    "Message": "orionis.mail.message",
    "Argument": "orionis.introspection.dependencies.entities.argument",
    "Env": "orionis.environment",
    "SecretKey": "orionis.foundation.config.app.validators",
    "Container": "orionis.container.container",
}
RX = re.compile(r"^(?:(async|await) )?([\w.]+)(?:\[[^\]]+\])?\(")


@cache
def index(src):
    classes = defaultdict(list)
    functions = defaultdict(list)
    others = defaultdict(list)
    for path in sorted((src / "orionis").rglob("*.py")):
        module = ".".join(path.relative_to(src).with_suffix("").parts)
        tree = ast.parse(path.read_text("utf8"))
        for n in tree.body:
            if isinstance(n, ast.ClassDef):
                classes[n.name].append(module)
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions[n.name].append(module)
            elif isinstance(n, ast.TypeAlias):
                others[n.name.id].append((module, n.value))
            elif isinstance(n, (ast.Assign, ast.AnnAssign)):
                target = n.target if isinstance(n, ast.AnnAssign) else n.targets[0]
                if isinstance(target, ast.Name):
                    others[target.id].append((module, n.value))
    return classes, functions, others


def records(code):
    result = []
    lines = code.strip().splitlines()
    while lines:
        first = lines.pop(0).strip()
        if not first or first.startswith("#"):
            continue
        if first.startswith("from "):
            result.append(("import", first))
            continue
        text = first
        while (
            sum(text.count(k) for k in "([{") > sum(text.count(k) for k in ")]}")
            and lines
        ):
            text += " " + lines.pop(0).strip()
        result.append(("signature" if RX.match(text) else "other", text))
    return result


def domain(slug):
    section = slug.split("/")[0]
    return {
        "application": ("foundation", "container", "support", "environment", "aio"),
        "utilities": ("introspection", "aio", "support"),
        "testing": ("test",),
        "validation": ("validation", "schemas"),
        "environment": ("environment", "foundation", "support", "encryption"),
    }.get(section, (section,))


def modules(name, table, slug, over=None):
    vals = list(table.get(name, ()))
    prefer = over or FIXED.get(name)
    return sorted(
        vals,
        key=lambda mod: (
            mod != prefer,
            not any(mod.startswith("orionis." + x + ".") for x in domain(slug)),
            ".contracts." in mod,
            mod,
        ),
    )


def resolve(src, b, name, imports):
    classes, functions, _ = index(src)
    slug = b.page.split("/", 1)[1]
    own, _, key = name.rpartition(".")
    owners = OWNERS.get(slug, "").split()
    if (
        slug == "utilities/introspection/dependencies-and-discovery"
        and key == "__post_init__"
    ):
        owners = ["Argument" if b.ordinal == 6 else "Signature"]
    if (
        slug == "utilities/introspection/dependencies-and-discovery"
        and key == "getFields"
    ):
        owners = ["Signature"]
    if (
        slug == "application/container/scopes-and-concurrency"
        and "contextvars.Token" in b.code
    ):
        owners = ["ScopedContext"]
    if (
        slug == "console/api-reference"
        and own == "Reactor"
        and key == "getFacadeAccessor"
    ):
        imports["Reactor"] = "orionis.support.facades.reactor"
    if slug == "console/command-routing":
        imports["Command"] = "orionis.console.fluent.command"
    if slug == "console/console-output" and b.ordinal == 6:
        owners = ["Executor"]
        imports["Executor"] = "orionis.console.output.executor"
    validators = {
        "IsValidLevel": "orionis.foundation.config.logging.validators",
        "IsValidPath": "orionis.foundation.config.logging.validators",
        "ValidateKeyName": "orionis.environment.validators",
        "ValidateTypes": "orionis.environment.validators",
    }
    public = own or key
    if public in validators:
        obj = getattr(importlib.import_module(validators[public]), public)
        yield (getattr(obj, key) if own else obj), validators[public] + "." + name
        return
    if own:
        owners = [own]
    if key in classes and not own:
        for mod in modules(key, classes, slug, imports.get(key)):
            try:
                yield getattr(importlib.import_module(mod), key), f"{mod}.{key}"
            except (AttributeError, ImportError):
                continue
        return
    for owner in owners:
        for mod in modules(owner, classes, slug, imports.get(owner)):
            try:
                cls = getattr(importlib.import_module(mod), owner)
                target = inspect.getattr_static(cls, key)
                if isinstance(target, (classmethod, staticmethod)):
                    target = target.__func__
                yield target, f"{mod}.{owner}.{key}"
            except (ImportError, AttributeError):
                continue
    if not own:
        for mod in modules(key, functions, slug, imports.get(key)):
            try:
                yield getattr(importlib.import_module(mod), key), f"{mod}.{key}"
            except (ImportError, AttributeError):
                continue


def shape_doc(node):
    a = node.args
    out = []
    pos = [*a.posonlyargs, *a.args]
    defs = [None] * (len(pos) - len(a.defaults)) + a.defaults

    def add(arg, kind, default):
        if arg is None:
            return
        if arg.arg in ("self", "cls"):
            return
        out.append((arg.arg, kind, default))

    for i, (arg, default) in enumerate(zip(pos, defs, strict=True)):
        add(arg, "P" if i < len(a.posonlyargs) else "A", default)
    add(a.vararg, "*", None)
    for arg, d in zip(a.kwonlyargs, a.kw_defaults, strict=True):
        add(arg, "K", d)
    add(a.kwarg, "**", None)
    return out


def shape_real(sig):
    kinds = ["P", "A", "*", "K", "**"]
    return [
        (p.name, kinds[p.kind], p.default)
        for p in sig.parameters.values()
        if p.name not in ("self", "cls")
    ]


def match(expected, actual, fn):
    if len(expected) != len(actual):
        return False
    for (name, kind, doc), (k, kd, val) in zip(expected, actual, strict=True):
        if (name, kind) != (k, kd) or (
            (doc is None) != (val is inspect.Parameter.empty)
        ):
            return False
        if doc is not None:
            try:
                v = ast.literal_eval(doc)
            except (ValueError, TypeError):
                # Named defaults can be enum members, process-root Paths or module sentinels.
                if isinstance(doc, ast.Name):
                    namespace = vars(inspect.getmodule(fn))
                    named = (
                        _HAS_DEFAULT_FACTORY
                        if doc.id == "__FACTORY__"
                        else namespace.get(doc.id, inspect.Parameter.empty)
                    )
                elif isinstance(doc, ast.Attribute) and isinstance(doc.value, ast.Name):
                    enum = vars(inspect.getmodule(fn)).get(doc.value.id)
                    named = getattr(enum, doc.attr, inspect.Parameter.empty)
                else:
                    return False
                if val is not named:
                    return False
            else:
                if v != val and not (
                    v is not None and type(v).__name__ == "str" and v == str(val)
                ):
                    return False
    return True


def verify(src, b, diagnostics=None):
    annotations = [] if diagnostics is None else diagnostics
    start = len(annotations)
    sigs = []
    witness = []
    fail = []
    imports = {}
    for kind, s in records(b.code):
        if kind == "import":
            n = ast.parse(s).body[0]
            mod = importlib.import_module(n.module)
            for entry in n.names:
                assert hasattr(mod, entry.name)
                imports[entry.asname or entry.name] = n.module
            continue
        if kind == "other":
            w = other_declaration(src, b, s)
            if w:
                witness.append(w)
            else:
                fail.append("Declaración pendiente: " + s)
            continue
        m = RX.match(s)
        marker, name = m.groups()
        opening = m.end() - 1
        try:
            n = ast.parse(
                "def declared"
                + s[opening:]
                .replace("<factory>", "__FACTORY__")
                .replace("-> callback result", "-> object")
                .replace("-> resultado del callback", "-> object")
                + ": pass"
            ).body[0]
        except SyntaxError:
            fail.append("Sintaxis de firma " + s)
            continue
        expected = shape_doc(n)
        candidates = []
        ok = False
        for obj, qual in resolve(src, b, name, imports):
            if inspect.isclass(obj):
                try:
                    sig = inspect.signature(obj, annotation_format=Format.STRING)
                    variants = [(sig, obj)]
                except (ValueError, TypeError):
                    variants = []
                original = getattr(obj, "__init__", None)
            else:
                original = obj
                variants = []
            overloads = (
                get_overloads(original)
                if hasattr(original, "__module__") and hasattr(original, "__qualname__")
                else []
            )
            for fn in [*overloads, original] if original is not None else []:
                try:
                    variants.append(
                        (inspect.signature(fn, annotation_format=Format.STRING), fn)
                    )
                except (TypeError, ValueError):
                    pass
            for sig, fn in variants:
                if bool(marker) != inspect.iscoroutinefunction(
                    fn
                ) and not inspect.isasyncgenfunction(fn):
                    continue
                if match(expected, shape_real(sig), fn):
                    if not inspect.isclass(obj):
                        declared = {
                            arg.arg: ast.unparse(arg.annotation)
                            for arg in [
                                *n.args.posonlyargs,
                                *n.args.args,
                                *n.args.kwonlyargs,
                            ]
                            if arg.annotation is not None
                            and arg.arg not in ("self", "cls")
                        }
                        typed = {k: p.annotation for k, p in sig.parameters.items()}
                        if n.returns is not None:
                            declared["return"] = ast.unparse(n.returns)
                            typed["return"] = sig.return_annotation

                        def norm(text):
                            return (
                                str(text)
                                .replace("'", "")
                                .replace('"', "")
                                .replace(" ", "")
                                .replace("typing.", "")
                                .replace("contextvars.", "")
                                .replace("asyncio.", "")
                            )

                        for key, value in declared.items():
                            if (
                                key in typed
                                and typed[key] is not inspect.Signature.empty
                                and norm(value) != norm(typed[key])
                            ):
                                annotations.append(
                                    (b.page, b.ordinal, qual, key, value, typed[key])
                                )
                    sigs.append(qual)
                    ok = True
                    break
                if len(candidates) < 3:
                    candidates.append(qual + ": " + str(sig)[:140])
            if ok:
                break
        if not ok:
            fail.append("Firma " + s + " / " + ", ".join(candidates))
    # A displayed summary can combine overloads or use the public spelling of Self/T.
    # Keep the actual and displayed annotations explicit so a later change cannot pass silently.
    differences = {
        (
            "Application.path",
            "key",
            "str | None",
            "None",
        ): "resumen de las sobrecargas de path",
        (
            "Application.path",
            "return",
            "Path | Mapping[str, Path] | None",
            "Mapping[str, Path]",
        ): "resumen de las sobrecargas de path",
        (
            "Application.routingPaths",
            "key",
            "str | None",
            "None",
        ): "resumen de las sobrecargas de routingPaths",
        (
            "Application.routingPaths",
            "return",
            "list[Path] | dict | None",
            "options.RoutingPaths",
        ): "el alias RoutingPaths cubre el registro completo",
        (
            "Container.make",
            "key",
            "str",
            "type[T]",
        ): "sobrecarga con clave de cadena de Container.make",
        (
            "Container.make",
            "return",
            "Any",
            "T",
        ): "sobrecarga con clave de cadena de Container.make",
        (
            "Loop.execute",
            "return",
            "R",
            "Any",
        ): "R es el retorno de las dos sobrecargas de Loop.execute",
        (
            "Task.on",
            "callback",
            "Callable",
            "Callable[[TaskEventEntity], object]",
        ): "el callback de on recibe TaskEventEntity",
        (
            "Attachment.fromStorage",
            "return",
            "Attachment",
            "Self",
        ): "Self corresponde a Attachment",
        (
            "BoundedExecutor.run",
            "return",
            "object",
            "T",
        ): "run devuelve el tipo T del resultado del callback",
    }
    notes = []
    for _, _, qual, arg, displayed, actual in annotations[start:]:
        owner = ".".join(qual.split(".")[-2:])
        note = differences.get((owner, arg, displayed, actual))
        if note:
            if note not in notes:
                notes.append(note)
        else:
            fail.append(f"Anotación de {qual}.{arg}: {displayed} frente a {actual}.")
    if notes:
        witness.append("Equivalencias comprobadas: " + ", ".join(notes) + ".")
    if sigs:
        witness.insert(
            0,
            "Parámetros, modalidad y valores predeterminados comprobados para "
            + ", ".join(sigs)
            + ".",
        )
    if fail:
        return b.result(
            "parcial" if witness else "bloqueado",
            " ".join(witness) or "Se examinó la declaración del tag.",
            " | ".join(fail),
        )
    return b.result("declaración", " ".join(witness))


def other_declaration(src, b, s):
    if s.startswith("CORE_COMMANDS:"):
        from orionis.console.core.commands import CORE_COMMANDS

        assert isinstance(CORE_COMMANDS, tuple)
        return f"CORE_COMMANDS es una tupla con {len(CORE_COMMANDS)} comandos."
    if s == "name: str":
        from orionis.logging.logger import Logger

        assert "name" in vars(Logger) or "name" in inspect.getsource(Logger)
        return "Logger expone el nombre del canal."
    if " = " in s and s.partition(" = ")[0] in (
        "Recipients",
        "MessageCallback",
        "Delivery",
        "TransportFactory",
        "FailedResolver",
        "FailureCallback",
    ):
        key, _, txt = s.partition(" = ")
        entries = index(src)[2][key]
        check = ast.unparse(ast.parse(txt, mode="eval").body)
        for module, node in entries:
            if not module.startswith(("orionis.mail", "orionis.queues")):
                continue
            value = ast.unparse(node)
            if value.replace("'", "").replace('"', "") == check.replace(
                "'", ""
            ).replace('"', ""):
                return "Alias " + module + "." + key + " = " + check + "."
    return None
