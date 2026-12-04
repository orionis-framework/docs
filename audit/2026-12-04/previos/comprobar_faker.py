"""Reproduce the bilingual Faker catalog with Orionis 1.10.3, Faker 40.54.0.

With the release Python, run from the documentation root:
    python audit/2026-12-04/previos/comprobar_faker.py ../framework --extras PATH
Install the optional dependencies in a separate directory using:
    uv pip install --python RELEASE_PYTHON --target PATH Pillow==13.0.0 xmltodict==1.0.5
"""

from pathlib import Path
import sys


def native_aliases(backend):
    aliases = {}
    for name in dir(backend):
        if name.startswith("_") or name == "seed":
            continue
        first, *rest = name.split("_")
        mapped = first + "".join(w[:1].upper() + w[1:] for w in rest)
        aliases[mapped] = name
    return aliases


def setup_block(block):
    namespace = {"__name__": "__main__"}
    exec(compile(block.code, block.page, "exec"), namespace)
    factory = namespace["SampleFactory"](locale="en_US", seed=7)
    attrs = factory.definition()
    assert list(attrs) == ["value"] and isinstance(attrs["value"], str)
    from faker import Faker

    native = Faker("en_US")
    native.seed_instance(7)
    assert attrs["value"] == native.word()
    model = namespace["SampleFactory"](locale="en_US", seed=7).make()
    assert type(model) is namespace["SampleRecord"] and model.value == attrs["value"]
    return (
        namespace,
        f"SampleFactory(en_US, seed=7).definition() y make() produjeron SampleRecord con value={model.value!r}, igual a Faker.word() del backend.",
    )


def diagnostic(value):
    from collections.abc import Collection
    from datetime import date, datetime, time, timedelta
    from decimal import Decimal
    from enum import Enum

    if value is None or isinstance(value, (int, float, bool, Decimal)):
        return repr(value)
    if isinstance(value, (date, datetime, time, timedelta, Enum)):
        return str(value)[:82]
    if isinstance(value, str):
        return f"str({len(value)} caracteres)"
    if isinstance(value, Collection):
        return f"{type(value).__name__}({len(value)} elementos)"
    return type(value).__module__ + "." + type(value).__qualname__


def extract(block):
    import ast

    tree = ast.parse(block.code)
    i, setup = next(
        (i, n)
        for i, n in enumerate(tree.body)
        if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "fake" for t in n.targets)
    )
    keywords = {k.arg: ast.literal_eval(k.value) for k in setup.value.value.keywords}
    return tree.body[i + 1 :], keywords["locale"], keywords["seed"]


def expected_from_backend(nodes, namespace, backend, aliases, filename):
    import ast
    from copy import deepcopy
    from inspect import signature
    from faker.providers.date_time import Provider as NativeTimeProvider
    from orionis.support.facades import DateTime

    class NativeCalls(ast.NodeTransformer):
        def visit_Call(self, node):
            self.generic_visit(node)
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "fake"
            ):
                target = getattr(backend, node.func.attr)
                if isinstance(getattr(target, "__self__", None), NativeTimeProvider):
                    params = list(signature(target).parameters)
                    if (
                        "tzinfo" in params
                        and len(node.args) <= params.index("tzinfo")
                        and all(k.arg != "tzinfo" for k in node.keywords)
                    ):
                        node.keywords.append(
                            ast.keyword(
                                arg="tzinfo",
                                value=ast.Name(id="app_timezone", ctx=ast.Load()),
                            )
                        )
            return node

        def visit_Attribute(self, node):
            self.generic_visit(node)
            if isinstance(node.value, ast.Name) and node.value.id == "fake":
                node.attr = aliases[node.attr]
            return node

    transformed = NativeCalls().visit(ast.Module(body=deepcopy(nodes), type_ignores=[]))
    env = dict(namespace, fake=backend, app_timezone=DateTime.getZoneInfo())
    env.pop("value", None)
    exec(
        compile(
            ast.fix_missing_locations(transformed),
            filename + "/backend-reference",
            "exec",
        ),
        env,
    )
    return env["value"]


def assert_match(name, actual, expected):
    from datetime import datetime
    from uuid import UUID

    if name == "getProviders":
        assert (
            all(type(a) is type(b) for a, b in zip(actual, expected, strict=True))
            and len(actual) > 10
        )
        return f"{len(actual)} clases de proveedor, en el orden del backend"
    if name == "provider":
        assert (
            actual is not None
            and type(actual) is type(expected)
            and actual.__provider__ == "faker.providers.person"
        )
        return "proveedor nativo person del mismo tipo"
    if name in ("uuid1", "uuid7"):
        version = int(name[-1])
        u, v = UUID(str(actual)), UUID(str(expected))
        assert u.version == v.version == version and u.variant == v.variant
        return f"UUID válido v{version} y variante {u.variant}"
    if name == "timeSeries":
        assert len(actual) == len(expected) >= 2
        for (a, x), (b, y) in zip(actual, expected, strict=True):
            assert abs((a - b).total_seconds()) < 3 and x == y
        assert all(
            (b[0] - a[0]).total_seconds() == 86400 for a, b in zip(actual, actual[1:])
        )
        return f"{len(actual)} observaciones, mismos valores e intervalos de 86400 s"
    if isinstance(actual, datetime) and isinstance(expected, datetime):
        assert abs((actual - expected).total_seconds()) <= 3
        return "datetime en el mismo intervalo que el backend (tolerancia 3 s)"
    assert type(actual) is type(expected) and actual == expected, (
        diagnostic(actual),
        diagnostic(expected),
    )
    return "igualdad exacta de tipo y valor"


def special_checks(name, value, fake):
    import csv
    import hashlib
    from io import BytesIO, StringIO
    import ipaddress
    import json
    import re
    import tarfile
    from urllib.parse import urlsplit
    from uuid import UUID
    from xml.etree import ElementTree
    import zipfile

    if name == "image":
        from PIL import Image

        with Image.open(BytesIO(value)) as im:
            assert im.size == (32, 32) and im.format == "PNG"
            im.load()
        return "PNG decodificado de 32×32 píxeles"
    if name == "xml":
        tree = ElementTree.fromstring(value)
        assert tree.tag
        return f"XML bien formado, raíz {tree.tag}"
    if name in ("tar", "zip"):
        reader = (
            tarfile.open(fileobj=BytesIO(value), mode="r:*")
            if name == "tar"
            else zipfile.ZipFile(BytesIO(value))
        )
        with reader:
            files = reader.getmembers() if name == "tar" else reader.infolist()
            assert len(files) == 1
            size = files[0].size if name == "tar" else files[0].file_size
            assert 64 <= size <= 128
        return f"archivo {name} leído, 1 miembro de {size} bytes"
    if name in ("json", "jsonBytes"):
        rows = json.loads(value)
        assert isinstance(rows, list) and len(rows) == 2
        return "JSON deserializado con dos filas"
    if name in ("csv", "dsv", "tsv", "psv"):
        delim = {"csv": ",", "dsv": ",", "tsv": "\t", "psv": "|"}[name]
        records = list(csv.reader(StringIO(value), delimiter=delim))
        assert len(records) == 2 and all(len(row) > 0 for row in records)
        return f"2 registros delimitados, {len(records[0])} campos en el primero"
    if name in ("binary", "password"):
        assert len(value) == 16
        return "longitud solicitada 16"
    if name in ("md5", "sha1", "sha256"):
        assert len(value) == hashlib.new(name).digest_size * 2 and re.fullmatch(
            "[0-9a-fA-F]+", value
        )
        return f"{len(value)} dígitos hexadecimales"
    if name in ("ipv4", "ipv4Private", "ipv4Public", "ipv6"):
        address = ipaddress.ip_address(value)
        assert address.version == (6 if name == "ipv6" else 4)
        if name == "ipv4Private":
            assert address.is_private
        if name == "ipv4Public":
            assert not address.is_private
        return f"dirección IPv{address.version} válida"
    if name in ("url", "imageUrl"):
        u = urlsplit(value)
        assert u.scheme in ("https", "http") and u.netloc
        return "URL con esquema HTTP(S) y host"
    if name in (
        "asciiEmail",
        "asciiFreeEmail",
        "asciiSafeEmail",
        "email",
        "freeEmail",
        "safeEmail",
    ):
        user, host = value.split("@")
        assert user and "." in host
        return "parte local y dominio de correo presentes"
    if name == "uuid4":
        assert UUID(str(value)).version == 4
        return "UUID versión 4"
    if name == "setArguments":
        assert 1 <= int(value) <= 3 and fake.getArguments("small") == {
            "min_value": 1,
            "max_value": 3,
        }
        return "el parser aplicó el rango 1–3 registrado"
    if name == "getArguments":
        assert value == {"min_value": 1, "max_value": 3}
        return "se recuperó el grupo small registrado"
    if name == "delArguments":
        assert fake.getArguments("small") == {"min_value": 1}
        return "solo se eliminó max_value del grupo small"
    if name == "parse":
        person, number = value.split(" / ")
        assert person and 1 <= int(number) <= 3
        return "nombre y entero interpolado entre 1 y 3"
    if name == "isLeapYear":
        assert value is True
        return "2024 es bisiesto"
    if name == "provider":
        assert fake.provider("person") is None
        return "el nombre abreviado person devuelve None"
    if name == "cif":
        import random
        from faker import Faker

        def draw(global_seed):
            random.seed(global_seed)
            backend = Faker("es_ES")
            backend.seed_instance(7)
            return backend.cif()

        assert draw(11) == draw(11) and draw(11) != draw(12)
        return "en es_ES, se comprobó que cif también depende de la semilla global de Python"
    if name == "items":
        assert value == [("en_US", "Generator")]
        return "1 generador nativo para en_US"
    return ""


def verify_signatures(section, name, locale, namespace, seed):
    """Compare the printed signatures and invoke one representative per printed variant."""
    import inspect
    import re
    import random
    from faker import Faker
    from faker.generator import random as shared
    from faker.providers.date_time import Provider as NativeTimeProvider
    from orionis.support.facades import DateTime

    def annotation(value):
        import ast

        if value is inspect.Signature.empty:
            return None
        text = value if isinstance(value, str) else inspect.formatannotation(value)
        node = ast.parse(text, mode="eval").body
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            node = ast.parse(node.value, mode="eval").body
        return ast.dump(node)

    def compare_signature(locale_name, published):
        native = Faker(locale_name)
        native.seed_instance(seed)
        method = getattr(native, native_aliases(native)[name])
        signature = inspect.signature(method)
        # Build a signature with deferred annotations and compare its structure.
        import datetime

        dummy = {"datetime": datetime}
        declaration = published.removeprefix("fake.")
        exec(
            "from __future__ import annotations\n"
            + "def "
            + declaration
            + ":\n    pass",
            dummy,
        )
        as_printed = inspect.signature(dummy[name])
        for a, b in zip(
            as_printed.parameters.values(), signature.parameters.values(), strict=True
        ):
            assert (a.name, a.kind, a.default) == (b.name, b.kind, b.default), (
                name,
                locale_name,
                a,
                b,
            )
            assert annotation(a.annotation) == annotation(b.annotation), (
                name,
                locale_name,
                a,
                b,
            )
        assert annotation(as_printed.return_annotation) == annotation(
            signature.return_annotation
        ), (name, locale_name, signature, as_printed)
        return method

    primary = re.search(
        r"(?:Real signature for|Firma real para|Actual signature for) \x60[^\x60]+\x60:\s*\x60\x60\x60text\n(fake\.[^\n]+)",
        section,
    )
    assert primary, name
    compare_signature(locale, primary[1])

    variant_text = re.search(
        r"(?:Actual locale variants|Variantes reales por locale):\n(.*?)\n(?:Verified availability|Disponibilidad verificada):",
        section,
        flags=re.S,
    )
    if not variant_text:
        return ""
    reports = []
    for locale_names, printed in re.findall(
        r"^(\x60[^\n]+):\s*\x60\x60\x60text\n(fake\.[^\n]+)",
        variant_text[1],
        flags=re.M,
    ):
        candidates = re.findall(r"\x60([a-zA-Z_]+)\x60", locale_names)
        rep = next(
            (candidate for candidate in candidates if "_" in candidate), candidates[0]
        )
        raw = compare_signature(rep, printed)
        facade = namespace["SampleFactory"](locale=rep, seed=seed).fake
        random.seed(3022)
        shared.seed(3022)
        value = getattr(facade, name)()
        random.seed(3022)
        shared.seed(3022)
        kwargs = {}
        if (
            isinstance(raw.__self__, NativeTimeProvider)
            and "tzinfo" in inspect.signature(raw).parameters
        ):
            kwargs["tzinfo"] = DateTime.getZoneInfo()
        native_value = raw(**kwargs)
        assert_match(name, value, native_value)
        reports.append(rep)
    assert reports, name
    return (
        "Firmas, valores predeterminados y llamada de cada variante: "
        + ", ".join(reports)
        + "."
    )


def provider_block(block, setup, article, available, extras, missing):
    from faker import Faker
    from importlib.metadata import version
    import random
    from faker.generator import random as backend_shared
    import re

    name = block.heading.strip("`")
    nodes, locale, seed = extract(block)
    assert seed == 7 and locale in available[name]
    section = article.split(f"## `{name}`\n", 1)[1].split("\n## ", 1)[0]
    count = int(
        re.search(
            r"(?:Verified availability|Disponibilidad verificada): (\d+) locales",
            section,
        )[1]
    )
    assert count == len(available[name]), (name, count, len(available[name]))
    filename = f"{block.page}:{block.line}"
    code = compile(block.code, filename, "exec")
    namespace = setup.copy()
    extra_note = ""
    if name in ("image", "xml"):
        if (block.page, block.ordinal) in missing:
            extra_note = "La rama sin la dependencia devolvió None. "
            if not extras:
                return block.result(
                    "parcial",
                    extra_note,
                    "Para comprobar el valor generado, repetir con --extras PATH (Pillow y xmltodict).",
                )
        if extras and str(extras) not in sys.path:
            sys.path.append(str(extras))
    try:
        random.seed(3022)
        backend_shared.seed(3022)
        exec(code, namespace)
        actual = namespace["value"]
        assert namespace["fake"].locales == [locale]
        backend = Faker(locale)
        backend.seed_instance(seed)
        aliases = native_aliases(backend)
        random.seed(3022)
        backend_shared.seed(3022)
        expected = expected_from_backend(nodes, namespace, backend, aliases, filename)
        comparison = assert_match(name, actual, expected)
        variants = verify_signatures(section, name, locale, namespace, seed)
        extra = special_checks(name, actual, namespace["fake"])
        from faker.providers.date_time import Provider as NativeTimeProvider
        from inspect import signature

        observed = getattr(backend, aliases[name])
        if (
            isinstance(getattr(observed, "__self__", None), NativeTimeProvider)
            and "tzinfo" in signature(observed).parameters
        ):
            extra += (
                ". " if extra else ""
            ) + "cotejo con la zona de la aplicación cuando se omite tzinfo"
        if name in ("image", "xml"):
            distribution = "Pillow" if name == "image" else "xmltodict"
            extra += f" ({distribution} {version(distribution)})"
    finally:
        if name in ("image", "xml") and extras and str(extras) in sys.path:
            sys.path.remove(str(extras))
    witness = f"{name}({locale}, seed={seed}): {diagnostic(actual)}; {comparison} frente a Faker.{aliases[name]}()."
    witness += f" Firma publicada cotejada (parámetros, predeterminados, anotaciones y retorno). Disponible en {count}/110 locales."
    if variants:
        witness += " " + variants
    if extra:
        witness += " " + extra + "."
    return block.result("ejecutado", extra_note + witness)


def main():
    import argparse
    from collections import Counter, defaultdict
    from contextlib import chdir
    from importlib.metadata import version
    from tempfile import TemporaryDirectory
    from lote import HERE, DOCS, bloques, save
    from repetir import check_origin
    from faker import Faker
    from faker.config import AVAILABLE_LOCALES

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_repo", type=Path)
    parser.add_argument("--extras", type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "faker.tsv")
    args = parser.parse_args()
    check_origin(args.core_repo.resolve())
    assert version("Faker") == "40.54.0"
    extras = args.extras.resolve() if args.extras else None
    output = args.output.resolve()
    available = defaultdict(set)
    for locale in AVAILABLE_LOCALES:
        aliases = native_aliases(Faker(locale))
        for name in aliases:
            available[name].add(locale)
    fixtures = {}
    rows = []
    tested = Counter()
    all_blocks = list(bloques({"faker"}))
    assert len(all_blocks) == 1376
    with TemporaryDirectory() as tmp, chdir(tmp):
        missing = set()
        from importlib.util import find_spec

        for b in all_blocks:
            if b.ordinal == 1:
                fixtures[b.page], _ = setup_block(b)
            elif (
                b.heading.strip("`") in ("image", "xml")
                and find_spec("PIL" if b.heading.strip("`") == "image" else "xmltodict")
                is None
            ):
                ns = fixtures[b.page].copy()
                exec(compile(b.code, b.page, "exec"), ns)
                assert ns["value"] is None
                missing.add((b.page, b.ordinal))
        for b in all_blocks:
            if b.ordinal == 1:
                fixtures[b.page], fact = setup_block(b)
                rows.append(b.result("ejecutado", fact))
                continue
            article = (DOCS / (b.page + ".md")).read_text("utf8")
            try:
                row = provider_block(
                    b, fixtures[b.page], article, available, extras, missing
                )
                rows.append(row)
                tested[extract(b)[1]] += 1
            except Exception as error:
                rows.append(
                    b.result(
                        "bloqueado",
                        f"Intento del ejemplo {b.heading} y su cotejo nativo.",
                        f"{type(error).__name__}: {error!s}",
                    )
                )
                print("FAIL", b.page, b.ordinal, b.heading, repr(error), flush=True)
    save(output, rows)
    print("Locales de ejecución:", dict(sorted(tested.items())))
    print("Resultados:", Counter(r["estado"] for r in rows))


if __name__ == "__main__":
    main()
