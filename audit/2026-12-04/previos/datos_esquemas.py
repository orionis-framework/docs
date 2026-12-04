"""Comparar tipos y restricciones de los dos objetos y los cinco dialectos anunciados por el manual."""

from functools import cache
import re

from lote import DOCS
from orionis.database.compiler import SQLCompiler
from orionis.database.schema.blueprint import Blueprint
from orionis.database.exceptions import QueryException
from orionis.orm.schema.column import ColumnDefinition
from orionis.orm.schema.table import TableDefinition
from sqlalchemy.dialects import mssql, mysql, oracle, postgresql, sqlite


DIALECTS = {
    "sqlite": sqlite,
    "mysql": mysql,
    "pgsql": postgresql,
    "sqlserver": mssql,
    "oracle": oracle,
}


def column_options(column):
    def normalize(value):
        if isinstance(value, ColumnDefinition):
            return column_options(value)
        return value

    return {
        name: normalize(getattr(column, name))
        for name in ColumnDefinition.__slots__
        if name != "name"
    }


def ddl(col, name, driver):
    table = TableDefinition(name="audit_column", columns={name: col})
    sql = SQLCompiler(driver=driver).compileCreateTable(table)
    return str(sql.compile(dialect=DIALECTS[driver].dialect()))


def probe_definition(n, method):
    args = {
        6: (12, 2),
        9: (80,),
        11: (80,),
        19: ("draft", "published"),
        24: (12, 2),
        27: (2,),
        28: (80,),
        29: (2,),
        30: (80,),
        33: (16,),
        34: (64,),
    }
    opts = {"constraint_name": "article_status"} if n == 19 else {}
    return getattr(Blueprint(), method)("sample", *args.get(n, ()), **opts)


@cache
def ddl_sections(page):
    paragraphs = (DOCS / (page + ".md")).read_text("utf-8").splitlines()
    return [
        dict(
            re.findall(
                r"\x60(sqlite|mysql|pgsql|sqlserver|oracle)\x60:\s*\x60([^\x60]+)\x60",
                line,
            )
        )
        for line in paragraphs
        if "\x60sqlite\x60:" in line and "\x60oracle\x60:" in line
    ]


def column_type(block, ns):
    col, equivalent = ns["column"], ns["model_column"]
    assert ns["table"].columns() == (col,) and type(equivalent) is type(col)
    assert column_options(col) == column_options(equivalent)
    n = block.ordinal
    if n >= 37:
        for current in (col, equivalent):
            try:
                ddl(current, col.name, "sqlite")
            except QueryException as error:
                assert "No SQL type registered" in str(error), str(error)
            else:
                raise AssertionError("Se esperaba el rechazo documentado del marcador")
        return block.result(
            "ejecutado",
            f"Blueprint y ORM produjeron {col.column_type.value} con las mismas opciones. El compilador procesó ambas definiciones y rechazó el marcador mediante QueryException.",
        )
    sql = ddl(col, col.name, "sqlite")
    assert sql == ddl(equivalent, col.name, "sqlite")
    method = block.heading.split(":")[0].strip().strip("\x60")
    probe = probe_definition(n, method)
    fragments = ddl_sections(block.page)[n - 1]
    assert set(fragments) == set(DIALECTS)
    for driver, expected in fragments.items():
        compiled = ddl(probe, "sample", driver)
        actual = next(
            line.strip().rstrip(",")[len("sample ") :]
            for line in compiled.splitlines()
            if line.strip().startswith("sample ")
        )
        assert actual == expected, (driver, actual, expected)
    column_line = next(
        line.strip().rstrip(",")
        for line in sql.splitlines()
        if re.match(r"\s*[\"\[]?" + re.escape(col.name) + r"\b", line)
    )
    return block.result(
        "ejecutado",
        f"Blueprint y ORM coincidieron en tipo, opciones y DDL SQLite ({column_line}). La declaración de referencia de la guía coincidió literalmente con los cinco dialectos (SQLite, MySQL, PostgreSQL, SQL Server, Oracle).",
    )


def modifier(b, ns):
    n = b.ordinal
    if n <= 9:
        value = ns["value"]
        tests = {
            1: ("is_primary", True),
            2: ("is_nullable", True),
            4: ("is_unique", True),
            5: ("has_index", True),
            7: ("is_auto_increment", True),
            8: ("comment_text", "Public display name"),
        }
        if n == 9:
            assert value is True
            return b.result(
                "declaración",
                "hasDefault() devolvió True tras registrar explícitamente None.",
            )
        if n == 6:
            assert (value.foreign_ref.table, value.foreign_ref.column) == (
                "users",
                "id",
            )
            return b.result(
                "declaración",
                "ForeignReference conserva la tabla users y la columna id.",
            )
        if n == 3:
            assert value.hasDefault() and value.default_value() == "pending"
            return b.result(
                "ejecutado",
                "Se llamó al default almacenado por la declaración y devolvió pending.",
            )
        name, expected = tests[n]
        assert getattr(value, name) == expected
        if n == 7:
            assert value.is_primary
        return b.result(
            "declaración",
            f"{type(value).__name__} conservó {name}={expected!r}"
            + (" y la clave primaria." if n == 7 else "."),
        )
    table = ns["table"]
    if n == 10:
        assert [c.name for c in table.columns()] == [
            "created_at",
            "updated_at",
        ] and all(c.timezone and c.is_nullable for c in table.columns())
        return b.result(
            "declaración",
            "Blueprint registró created_at y updated_at, ambas anulables y con zona horaria.",
        )
    (item,) = table.definitions()
    if n == 11:
        assert item.columns == ("team_id", "user_id")
        detail = "PRIMARY KEY(team_id,user_id)"
    elif n in (12, 13):
        c = item.constraint
        expected = ("team_id", "email") if n == 12 else ("team_id", "active")
        assert c.columns == expected and c.name == (
            "uq_team_email" if n == 12 else "ix_team_active"
        )
        if n == 13:
            assert not c.unique
        detail = f"{type(c).__name__} {c.name} sobre " + ", ".join(c.columns)
    elif n == 14:
        c = item.foreign
        assert (c.columns, c.ref_table, c.ref_columns, c.name) == (
            ("user_id",),
            "users",
            ("id",),
            "fk_membership_user",
        )
        detail = "FOREIGN KEY fk_membership_user de user_id a users.id"
    elif n == 15:
        assert item.text == "Team memberships"
        detail = "COMMENT Team memberships"
    return b.result(
        "declaración", "Se inspeccionó la definición del Blueprint: " + detail + "."
    )
