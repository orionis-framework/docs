"""Verify concrete wire representations, metadata values, projection and message variants."""

import argparse
import ast
import asyncio
import csv
from datetime import UTC, datetime
import json
from pathlib import Path
import re
import typing

import msgspec
from orionis.metadata import VERSION

AUDIT = Path(__file__).resolve().parents[1]
PAGES = AUDIT.parents[1] / "src/content/docs"


def reference(locale, slug, owner, member):
    """Link a field only when the owning declaration is identifiable on the page."""
    prefix = f"{locale}/{slug}"
    text = (PAGES / locale / (slug + ".md")).read_text("utf-8")
    owner_word = re.compile(r"(?<!\w)" + re.escape(owner) + r"(?!\w)")
    word = re.compile(r"(?<!\w)" + re.escape(member) + r"(?!\w)") if member else None
    for i, line in enumerate(text.splitlines(), 1):
        if i <= 6 or not owner_word.search(line):
            continue
        if line.strip().startswith(("from ", "import ")):
            continue
        if (
            member
            and word.search(line)
            and (line.startswith("|") or owner + "." + member in line)
        ):
            return f"{prefix}:{i}"
        if not member and (
            owner + "(" in line or line.startswith("#") or line.startswith("|")
        ):
            return f"{prefix}:{i}"
    if member:
        for block in re.finditer(r"^```python\s*\n(.*?)^```", text, re.M | re.S):
            try:
                tree = ast.parse(block[1])
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                function = ast.unparse(node.func)
                if function.split(".")[-1] == owner:
                    for param in node.keywords:
                        if param.arg == member:
                            return f"{prefix}:{text.count(chr(10), 0, block.start(1)) + param.lineno}"
    # Some guides explain the operation as a whole. Avoid pointing a generic
    # key such as "id", "value", or "title" at an unrelated object or metadata.
    return prefix


class Results:
    def __init__(self):
        with (AUDIT / "individual/pendientes-iniciales.tsv").open(
            encoding="utf-8"
        ) as f:
            self.candidates = {r["símbolo"] for r in csv.DictReader(f, delimiter="\t")}
        self.rows = {}

    def add(self, target, members, slug, explanation):
        base = (
            target
            if isinstance(target, str)
            else f"{target.__module__}.{target.__qualname__}"
        )
        for member in members:
            key = base + ("." + member if member else "")
            if key not in self.candidates:
                continue
            refs = [
                reference(lang, slug, base.split(".")[-1], member)
                for lang in ("en", "es")
            ]
            self.rows[key] = (
                key,
                "resultado o representación verificados por aserción",
                explanation,
                *refs,
            )

    def write(self, path):
        with path.open("w", encoding="utf-8", newline="") as f:
            csv.writer(f, delimiter="\t", lineterminator="\n").writerows(
                self.rows[k] for k in sorted(self.rows)
            )


def protocol(r):
    from orionis.mcp import (
        CacheHint,
        Completion,
        ContentAnnotations,
        Icon,
        InputRequiredResult,
        PromptArgument,
        ToolAnnotations,
    )
    from orionis.mcp.protocol.content import TextContent
    from orionis.mcp.protocol.requests import RequestParams
    from orionis.mcp.protocol.results import CallToolResult, CompleteResult

    def verify(cls, slug, fields):
        # Input attribute, wire key and fixture value are specified independently of the native descriptors.
        instance = cls(**{name: value for name, wire, value in fields})
        payload = msgspec.json.decode(msgspec.json.encode(instance))
        for name, wire, value in fields:
            expected = msgspec.json.decode(msgspec.json.encode(value))
            assert getattr(instance, name) == value and payload[wire] == expected, (
                cls,
                name,
                payload,
            )
            r.add(
                cls,
                [name],
                slug,
                f"{cls.__name__} conserva el valor entregado a {name} y lo serializa como {wire}={json.dumps(expected, ensure_ascii=False)}.",
            )
        r.add(
            cls,
            [""],
            slug,
            f"Se construyó {cls.__name__} y se verificaron tras msgspec.json.encode las claves "
            + ", ".join(w for _, w, _ in fields)
            + ".",
        )

    verify(
        CacheHint,
        "mcp/responses-and-content",
        [("ttl_ms", "ttlMs", 3000), ("scope", "cacheScope", "public")],
    )
    verify(
        Icon,
        "mcp/responses-and-content",
        [
            ("src", "src", "https://example.test/i.png"),
            ("mime_type", "mimeType", "image/png"),
            ("sizes", "sizes", ("32x32",)),
            ("theme", "theme", "dark"),
        ],
    )
    verify(
        ContentAnnotations,
        "mcp/responses-and-content",
        [
            ("audience", "audience", ("assistant",)),
            ("priority", "priority", 0.8),
            ("last_modified", "lastModified", "2026-10-01T00:00:00Z"),
        ],
    )
    verify(
        ToolAnnotations,
        "mcp/tools",
        [
            ("title", "title", "List"),
            ("read_only", "readOnlyHint", True),
            ("destructive", "destructiveHint", False),
            ("idempotent", "idempotentHint", True),
            ("open_world", "openWorldHint", False),
        ],
    )
    verify(
        PromptArgument,
        "mcp/prompts",
        [
            ("name", "name", "report"),
            ("description", "description", "Quarter"),
            ("title", "title", "Report"),
            ("required", "required", True),
        ],
    )
    verify(RequestParams, "mcp/advanced-workflows", [("meta", "_meta", {"sample": 3})])
    verify(
        Completion,
        "mcp/advanced-workflows",
        [
            ("values", "values", ("A", "B")),
            ("total", "total", 4),
            ("hasMore", "hasMore", True),
        ],
    )
    verify(TextContent, "mcp/responses-and-content", [("text", "text", "Ready")])
    verify(
        CallToolResult,
        "mcp/responses-and-content",
        [
            ("content", "content", (TextContent(text="Ready"),)),
            ("structuredContent", "structuredContent", {"sample": 3}),
            ("isError", "isError", False),
        ],
    )
    verify(
        CompleteResult,
        "mcp/advanced-workflows",
        [("meta", "_meta", {"v": 1}), ("resultType", "resultType", "complete")],
    )
    verify(
        InputRequiredResult,
        "mcp/advanced-workflows",
        [
            ("inputRequests", "inputRequests", {"check": {"method": "approval"}}),
            ("requestState", "requestState", "state"),
            ("meta", "_meta", {"v": 2}),
            ("resultType", "resultType", "input_required"),
        ],
    )


def identities(r):
    from orionis.auth import AccessToken, NewAccessToken
    from orionis.auth.entities.guard_result import GuardResult

    t = datetime(2026, 1, 1, tzinfo=UTC)
    values = dict(
        id=5,
        tokenable_type="demo",
        tokenable_id=7,
        name="report",
        abilities=frozenset({"read"}),
        created_at=t,
        expires_at=t,
        last_used_at=t,
        revoked_at=t,
    )
    token = AccessToken(**values)
    assert token.toDict() == values
    slug = "authentication/personal-access-tokens"
    for field, value in values.items():
        assert getattr(token, field) == value
        r.add(
            AccessToken,
            [field],
            slug,
            f"Se fijó {field} en un AccessToken y se comprobó tanto el atributo como la misma clave de la proyección toDict().",
        )
    r.add(
        AccessToken,
        ["", "toDict"],
        slug,
        "La proyección del token conserva las nueve claves públicas y valores configurados, incluidas las fechas con zona horaria.",
    )
    issued = NewAccessToken(access_token=token, plain_text="test-only")
    assert issued.access_token is token and issued.plain_text == "test-only"
    assert issued.toDict() == {"access_token": values} and "test-only" not in repr(
        issued
    )
    r.add(
        NewAccessToken,
        ["", "access_token", "plain_text", "toDict"],
        slug,
        "Se recuperó la credencial de prueba con plain_text. Ni repr ni toDict la incluyeron. access_token se proyectó como los nueve metadatos comprobados.",
    )
    from orionis.auth.contracts.authenticatable import IAuthenticatable
    from unittest.mock import Mock

    person = Mock(spec=IAuthenticatable)
    result = GuardResult(
        identity=person, guard="token", abilities=frozenset({"read"}), credential_id=5
    )
    assert result.identity is person and (
        result.guard,
        result.abilities,
        result.credential_id,
    ) == ("token", frozenset({"read"}), 5)
    r.add(
        GuardResult,
        ["", "identity", "guard", "abilities", "credential_id"],
        "authentication/configuration-and-guards",
        "Se construyó el resultado con una identidad de prueba y se contrastaron referencia, nombre de guard, habilidad read y credential_id=5.",
    )


async def schemas(r):
    from orionis.schemas import (
        Schema as InputSchema,
        constraints as c,
        fields as f,
        metadata as m,
    )
    from orionis.schemas.exceptions.validation import ValidationException
    from orionis.schemas.validator import Schema as Validator

    slug = "validation/constraints-and-reference"
    for typ in (
        c.GreaterThan,
        c.GreaterThanOrEqual,
        c.LessThan,
        c.LessThanOrEqual,
        c.MaxLength,
        c.MinLength,
        c.MultipleOf,
        c.Pattern,
        c.TimezoneAware,
        c.TimezoneNaive,
    ):
        args = (
            []
            if typ in {c.TimezoneAware, c.TimezoneNaive}
            else ["x+"]
            if typ is c.Pattern
            else [3]
        )
        obj = typ(*args, message="check")
        assert obj.message == "check"
        r.add(
            typ,
            ["message"],
            slug,
            f"El constructor {typ.__name__} conserva el texto comprobado para message al usarlo como argumento por palabra clave.",
        )
        if args:
            key = "regex" if typ is c.Pattern else "value"
            assert getattr(obj, key) == args[0]
            r.add(
                typ,
                [key],
                slug,
                f"El primer argumento de {typ.__name__} se conserva en {key} con valor {args[0]!r}.",
            )
    for typ, attr, value in [
        (m.Title, "value", "Code"),
        (m.Description, "value", "Inventory"),
        (m.Examples, "values", ["A", "B"]),
        (m.Extra, "data", {"local": True}),
        (m.ExtraJsonSchema, "data", {"format": "code"}),
        (m.Message, "text", "Invalid code"),
    ]:
        obj = typ(value)
        assert getattr(obj, attr) == value
        r.add(
            typ,
            ["", attr],
            "validation/declaring-schemas",
            f"Al construir {typ.__name__} se comprobó que su atributo {attr} conserva el argumento {value!r}.",
        )
    for name, alias in dict(
        Alias=typing.TypeAlias,
        Choice=typing.Literal,
        Constant=typing.Final,
        Field=typing.Annotated,
        Nullable=typing.Optional,
        Static=typing.ClassVar,
    ).items():
        assert getattr(f, name) is alias and name in f.__all__
        r.add(
            "orionis.schemas.fields." + name,
            [""],
            "validation/declaring-schemas",
            f"La identidad del alias público {name} es typing.{alias._name or alias.__name__} y está en el __all__ del módulo.",
        )

    class Sample(InputSchema, rename="camel"):
        stock_items: int

    sample = await Validator.validate({"stockItems": 3}, Sample)
    assert isinstance(sample, Sample) and sample.toDict() == {"stock_items": 3}
    r.add(
        InputSchema,
        ["", "toDict"],
        "validation/declaring-schemas",
        "Se validó stockItems=3 con rename='camel'. La instancia se proyectó como {'stock_items': 3}.",
    )
    try:
        await Validator.validate({}, Sample)
    except ValidationException as exc:
        error = exc.error()
        assert "stockItems" in repr(error) or "stock_items" in repr(error), error
        r.add(
            ValidationException,
            ["", "error"],
            "validation/validation-and-errors",
            "La validación de un campo obligatorio ausente lanzó ValidationException y error() identificó el campo.",
        )
    else:
        raise AssertionError("Expected absent field to fail")
    r.add(
        Validator,
        ["", "validate"],
        "validation/validation-and-errors",
        "Se comprobó una instancia tipada con su valor y el error estructurado para el campo obligatorio omitido.",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    output = parser.parse_args().out
    assert VERSION == "1.10.3"
    results = Results()
    protocol(results)
    identities(results)
    asyncio.run(schemas(results))
    results.write(output)
    print(len(results.rows), "símbolos con resultados verificados")
