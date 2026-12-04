"""Run localized data-guide blocks against a temporary consumer and SQLite databases.

Run with the locked Python: python -X utf8 -B datos.py ../framework
"""

import argparse
import ast
import asyncio
from collections import Counter
import contextlib
import inspect
from pathlib import Path
import subprocess
import sys
import tempfile

from comun import HERE, backlog, page_blocks, read, save
from datos_fixtures import fresh, model_context, prepare
from datos_resultados import verify_method, verify_return, verify_values
from repetir import check_origin


def literal(block, ns):
    exec(compile(block.code, f"{block.page}:{block.line}", "exec"), ns)


def concise(obj):
    if hasattr(obj, "getBody"):
        return f"HTTP {obj.getStatusCode()} {obj.getBody().decode()[:200]}"
    if hasattr(obj, "getName") and hasattr(obj, "inTransaction"):
        return f"{type(obj).__name__}(name={obj.getName()}, inTransaction={obj.inTransaction()})"
    if hasattr(obj, "toSql") and hasattr(obj, "toPlan"):
        return "SQL " + obj.toSql().replace("\n", " ")[:150]
    if hasattr(obj, "toDict"):
        return str(obj.toDict())[:150]
    if hasattr(obj, "drivername"):
        return str(obj)
    if isinstance(obj, (list, tuple)):
        return (
            f"{type(obj).__name__}[{len(obj)}] "
            + str([concise(x) for x in obj[:2]])[:150]
        )
    if hasattr(obj, "all") and callable(obj.all):
        values = obj.all()
        if isinstance(values, (dict, list)):
            return f"{type(obj).__name__}({concise(values)})"
    if isinstance(obj, dict):
        return (
            "{"
            + ", ".join(f"{k}: {concise(v)}" for k, v in list(obj.items())[:8])[:207]
            + "}"
        )
    if isinstance(obj, (str, bool, int, float, bytes, type(None))):
        return repr(obj)[:165]
    if hasattr(obj, "row_count"):
        return f"{type(obj).__name__}(row_count={obj.row_count}, last_insert_id={obj.last_insert_id})"
    if hasattr(obj, "compile") and obj.__class__.__module__.startswith("sqlalchemy"):
        return str(obj).strip().replace("\n", " ")[:125]
    if hasattr(obj, "columnNames"):
        return f"tabla {obj.name}, columnas {list(obj.columnNames())}"
    if hasattr(obj, "table") and type(obj).__name__ == "SelectPlan":
        return f"SelectPlan(table={obj.table.name}, columns={obj.columns}, wheres={len(obj.wheres)})"
    return type(obj).__name__


def case_args(function, values):
    return [
        values[key]
        for key, x in inspect.signature(function).parameters.items()
        if key not in ("self", "cls")
        and x.default is inspect.Parameter.empty
        and x.kind not in (x.VAR_POSITIONAL, x.VAR_KEYWORD)
    ]


async def invoke(function, values):
    value = function(*case_args(function, values))
    if inspect.isawaitable(value):
        value = await value
    return value


async def inspect_block(b, locale, app, manager, testing_results):
    from orionis.database import Migrator, SeederRunner
    from orionis.orm import Collection, Model, Paginator, Relation
    from orionis.orm.contracts.query_builder import IQueryBuilder
    from orionis.orm.query import SelectPlan
    from orionis.database.contracts.connection import IConnection
    from orionis.database.contracts.connection_manager import IConnectionManager
    from orionis.support.facades import DB
    import importlib

    page = b.page.split("/", 1)[1]
    n = b.ordinal
    if page == "orm/testing":
        assert testing_results
        return b.result("ejecutado", testing_results[n])
    connection = await fresh(manager, page, n)
    ns = dict(
        model_context(),
        __name__="__main__",
        DB=DB,
        Collection=Collection,
        Relation=Relation,
        Paginator=Paginator,
        IConnection=IConnection,
        IConnectionManager=IConnectionManager,
        SelectPlan=SelectPlan,
    )
    Document = ns["Document"]
    Document.flushEvents()
    Document.removeGlobalScope("published_only")
    if page.startswith("orm/"):
        ns.update(
            team=await ns["Team"].findOrFail(1),
            player=await ns["Player"].findOrFail(1),
            tag=await ns["Tag"].findOrFail(3),
            article=await ns["Article"].findOrFail(1),
            document=await Document.findOrFail(1),
        )
        ns["team"].setRelation("players", await ns["team"].players().get())
        if page == "orm/model-api" and n in (27, 31):
            ns["article"].title = "Modified title"
            if n == 31:
                assert await ns["article"].save()
    if page == "orm/collections-and-pagination" and 6 <= n <= 14:
        literal(page_blocks(b.page)[4], ns)
    if page == "orm/events" and n > 1:
        literal(page_blocks(b.page)[0], ns)
    if page == "orm/scopes" and n in (3, 4, 5):
        literal(page_blocks(b.page)[1], ns)
    if page == "orm/soft-deletes" and n in (2, 3):
        ns["document"] = await Document.withTrashed().findOrFail(3)
    if page == "database/runtime-api":
        literal(page_blocks(b.page)[0], ns)
    if page == "database/migrations" and n in (4, 5, 6, 8, 9):
        await (await app.make(Migrator)).migrate()
    if page == "database/seeders" and n == 4:
        await manager.connection("reporting").statement("DELETE FROM flags")
    original_ns = dict(ns)
    tree = ast.parse(b.code)
    functions = [
        t for t in tree.body if isinstance(t, (ast.AsyncFunctionDef, ast.FunctionDef))
    ]
    classes = [t for t in tree.body if isinstance(t, ast.ClassDef)]
    observed = []
    phase = "ejecución del bloque"
    try:
        literal(b, ns)
        if page == "database/migrations" and n == 10:
            expected = ast.literal_eval(tree.body[0].value)
            rows = await (await app.make(Migrator)).status()
            assert all(set(r) == set(rows[0]) for r in expected) and [
                r["ran"] for r in expected
            ] == [True, False]
            return b.result(
                "declaración",
                "Salida ilustrativa con dos filas; el status() del migrador devolvió las mismas tres claves migration, ran, batch.",
            )
        values = dict(
            ns,
            manager=manager,
            connection=connection,
            db=await app.make(IQueryBuilder),
            note_id=1,
            body="First note",
            source_id=1,
            target_id=2,
            amount=10,
            message="Audit event",
            category_id=1,
            product_id=1,
            price=37,
            article_id=1,
            ids=[1],
            number=1,
            document_id=3 if page == "orm/soft-deletes" and n in (3, 4) else 1,
            team_id=1,
            player_id=1,
            tenant_id=1,
            tag_id=1,
            tag_ids=[2, 3],
            teams=[ns.get("team")],
            parents=[ns.get("team")],
        )
        if page == "database/runtime-api":
            table = ns["demo_table"]()
            values.update(table=table, plan=SelectPlan(table=table))
        if page in ("database/migrations", "database/seeders"):
            values.update(
                migrator=await app.make(Migrator), runner=await app.make(SeederRunner)
            )
            if n == 5 and page == "database/seeders":
                values["seeder"] = await app.build(
                    importlib.import_module(
                        "database.seeders.default_flags_seeder"
                    ).DefaultFlagsSeeder
                )
        if page == "orm/relationship-operations":
            values["relation"] = {
                23: ns["team"].players,
                30: ns["team"].profile,
                32: ns["team"].players,
                37: ns["player"].team,
            }.get(n, ns["team"].players)()
            if n == 38:
                values["parents"] = [ns["player"]]
        for node in functions:
            target = ns[node.name]
            phase = node.name
            if node.name in ("players_by_owner", "team_by_owner", "tags_by_owner"):
                owner = ns["player"] if node.name == "team_by_owner" else ns["team"]
                value = await target(owner).getResults()
            else:
                value = await invoke(target, values)
            observed.append(node.name + " → " + concise(value))
            await postconditions(page, n, node.name, value, ns, connection, observed)
            await verify_return(page, n, node.name, value, ns, connection, observed)
            if page == "orm/events" and n == 1:
                assert await ns["document"].fireEvent("saving")
                ns["document"].title = " "
                assert not await ns["document"].fireEvent("saving")
                observed.append(
                    "El listener aceptó un título y rechazó un espacio en blanco."
                )
        for node in classes:
            cls = ns[node.name]
            phase = cls.__name__
            if issubclass(cls, Model):
                model = cls()
                assert cls.__meta__.table.name
                info = "table=" + cls.__meta__.table.name
                if node.name == "Team":
                    for name in ("profile", "players", "tags"):
                        rel = getattr(model, name)()
                        assert isinstance(rel, Relation)
                    info += "; profile(), players(), tags() construyen relaciones"
                elif node.name in ("Player", "TeamProfile", "Tag"):
                    method = "teams" if node.name == "Tag" else "team"
                    assert isinstance(getattr(model, method)(), Relation)
                elif node.name == "Article" and hasattr(model, "setTitleAttribute"):
                    model.title = "  A  "
                    assert model.title == "A" and isinstance(model.label, str)
                    info += "; title='A', label=" + model.label
                observed.append(cls.__name__ + " " + info)
            elif hasattr(cls, "definition") and hasattr(cls, "make"):
                factory = cls(seed=7)
                attributes = factory.definition()
                assert isinstance(attributes, dict)
                observed.append(f"{cls.__name__}.definition() → {attributes}")
            elif hasattr(cls, "up") and hasattr(cls, "down"):
                obj = await app.build(cls)
                before = await schemas(connection)
                await obj.up()
                middle = await schemas(connection)
                await obj.down()
                after = await schemas(connection)
                assert before != middle and after != middle
                observed.append(
                    "up / down SQLite: "
                    + repr(
                        sorted(before.keys() ^ middle.keys())
                        or [t for t in middle if before.get(t) != middle[t]]
                    )
                    + "; se comprobó el cambio inverso"
                )
            elif node.name == "ProductCodeProvider":
                assert ns["fake"].productCode().startswith("P-")
                observed.append("productCode() → prefijo P-")
            elif node.name == "DocumentObserver":
                doc = ns["document"]
                doc.title = "  A  "
                assert await doc.fireEvent("saving") and doc.title == "A"
                doc.status = "locked"
                assert not await doc.fireEvent("deleting")
                observed.append("saving recortó título; deleting rechazó locked")
            elif node.name == "ProjectsV1Schema":
                assert cls.table_definition.hasColumn("slug")
                observed.append("table_definition tiene slug")
            elif node.name == "BootstrapDatabase":
                obj = cls()
                assert obj.default == "pgsql"
                observed.append(
                    "default=pgsql, pgsql.port=" + str(obj.connections.pgsql.port)
                )
            else:
                target = await app.build(cls)
                for m in node.body:
                    if (
                        not isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
                        or m.name == "__init__"
                    ):
                        continue
                    phase = cls.__name__ + "." + m.name
                    if "factory" in inspect.signature(cls).parameters and hasattr(
                        target, "_factory"
                    ):
                        target = cls(ns["ProductFactory"](seed=7))
                    value = await invoke(getattr(target, m.name), values)
                    observed.append(phase + " → " + concise(value))
                    await verify_method(
                        page, n, m.name, value, target, values, ns, connection, observed
                    )
        for name, obj in ns.items():
            imports = {
                a.asname or a.name
                for t in tree.body
                if isinstance(t, (ast.Import, ast.ImportFrom))
                for a in t.names
            }
            if (
                name.startswith("_")
                or name in imports
                or name in {n.name for n in classes + functions}
                or inspect.isclass(obj)
                or inspect.isfunction(obj)
                or inspect.ismodule(obj)
            ):
                continue
            if name not in original_ns or original_ns[name] is not obj:
                if hasattr(obj, "toSql") and hasattr(obj, "get"):
                    if page == "database/query-writes" and n in (2, 3):
                        mode = obj.toPlan().lock
                        assert mode.value == ("update" if n == 2 else "share")
                        observed.append(
                            name
                            + " SelectPlan.lock="
                            + mode.value
                            + "; SQLite no ofrece bloqueo de filas."
                        )
                        continue
                    rows = await obj.get()
                    observed.append(name + " → " + concise(rows))
                else:
                    observed.append(name + "=" + concise(obj))
        statements = [t for t in tree.body if isinstance(t, ast.Assert)]
        if statements:
            observed.append(
                "Aserciones literales verificadas: "
                + ", ".join(ast.unparse(t.test) for t in statements)
            )
        verify_values(page, n, ns, observed)
        if not observed:
            if all(isinstance(t, (ast.Import, ast.ImportFrom)) for t in tree.body):
                imports = [a.asname or a.name for t in tree.body for a in t.names]
                return b.result(
                    "declaración", "Imports resueltos: " + ", ".join(imports)
                )
            else:
                await mutation_evidence(page, n, ns, observed)
        if not observed:
            raise ValueError("faltó observar un resultado específico")
        state = (
            "declaración"
            if (page, n)
            in {
                ("database/commands", 1),
                ("database/schema", 7),
                ("orm/models-and-attributes", 1),
            }
            else "ejecutado"
        )
        return b.result(state, "; ".join(observed)[:1100])
    except Exception as exc:
        message = str(exc).splitlines() or [f"aserción de la sonda en {phase}"]
        detail = f"{type(exc).__name__}: {message[0][:240]}"
        return b.result(
            "parcial" if observed else "bloqueado",
            "; ".join(observed)[:820]
            or "Intento literal en consumidor SQLite aislado.",
            f"{phase}: {detail}",
        )


async def schemas(con):
    rows = await con.select("SELECT name, sql FROM sqlite_master WHERE type='table'")
    return {r["name"]: r["sql"] for r in rows}


async def mutation_evidence(page, n, ns, observed):
    if page == "orm/collections-and-pagination" and n == 2:
        routes = ns["Route"].export()["routes"]
        matching = [r for r in routes if "/articles/page/{number:int}" in str(r)]
        assert len(matching) == 1
        observed.append(
            "La exportación del router contiene la ruta registrada para ArticleListController y number:int."
        )
    elif page == "orm/model-api":
        observed.append(
            "Estado de Article tras el bloque: " + str(ns["article"].toDict())[:160]
        )
    elif page == "orm/events":
        observed.append(
            "saving tras flush: " + str(await ns["document"].fireEvent("saving"))
        )
    elif page == "orm/scopes":
        observed.append(
            "IDs visibles tras modificación de scope: "
            + str((await ns["Document"].orderBy("id").pluck("id")).all())
        )
    elif page == "orm/relationship-operations":
        observed.append(
            "caché players tras setRelation: "
            + str(ns["team"].getRelation("players").all())
        )
    elif page == "orm/factories" and n == 20:
        assert ns["state"]({"stock": 2}) == {"stock": 3} and ns["entry"](3) == {
            "price": 13
        }
        observed.append("state(stock=2) → 3; entry(3) → price 13")
    else:
        raise ValueError("requiere una aserción específica del efecto del bloque")


async def postconditions(page, n, name, value, ns, con, observed):
    if name == "transfer":
        balances = lambda: con.select("SELECT balance FROM accounts ORDER BY id")
        assert await balances() == [{"balance": 90}, {"balance": 60}]
        try:
            await ns["transfer"](1, 99, 5)
        except ValueError:
            pass
        else:
            raise AssertionError("No rechazó la cuenta de destino ausente")
        assert await balances() == [{"balance": 90}, {"balance": 60}]
        observed.append("commit y rollback: [90, 60]")
    elif name in (
        "manual_insert",
        "confirmed_insert",
        "preview_insert",
        "save_with_optional_event",
        "record_note",
    ):
        rows = await con.select("SELECT body FROM notes ORDER BY id")
        if name == "save_with_optional_event":
            assert rows[-1]["body"] == "retained" and all(
                r["body"] != "discarded" for r in rows
            )
        else:
            assert len(rows) == (1 if name == "preview_insert" else 2)
        observed.append("notas finales=" + str(rows))
    elif name in ("record_event", "report_event"):
        from orionis.support.facades import DB

        rows = await DB.select(
            "SELECT message FROM audit_log",
            name="reporting" if name == "report_event" else "sqlite",
        )
        assert rows == [{"message": "Audit event"}]
        observed.append("audit_log=" + str(rows))
    elif name == "check_sqlite":
        assert value == 3
    elif page == "database/runtime-api" and n in (14, 15, 16, 17):
        assert not con.inTransaction()
        observed.append("inTransaction=False al terminar")
    elif name in (
        "list_players",
        "roster_batched",
        "roster_with_extra_queries",
        "find_available_products",
        "available_products",
    ):
        assert len(value) > 0
    elif name == "run_example" and page == "database/query-writes":
        rows = await con.select("SELECT id,name,price FROM products ORDER BY id")
        if n == 4:
            assert rows[-1]["name"] == "Orionis kit"
        elif n == 5:
            assert rows[0]["price"] == 25
        elif n == 6:
            assert 1 not in [r["id"] for r in rows]
        observed.append("products=" + str(rows)[:175])


async def localized(locale, output, page_filter):
    from bootstrap.app import app
    from orionis.database.contracts.connection_manager import IConnectionManager

    await app.boot()
    try:
        manager = await app.make(IConnectionManager)
        testing = {}
        if not page_filter or page_filter == "orm/testing":
            cmd = [
                sys.executable,
                "-X",
                "utf8",
                "-B",
                "-c",
                "from orionis.console.cli import main; raise SystemExit(main())",
                "database:test-reference",
            ]
            result = subprocess.run(
                cmd, capture_output=True, text=True, encoding="utf8", errors="replace"
            )
            log = result.stdout + result.stderr
            if result.returncode == 0 and log.count("PASSED") >= 15:
                fact = f"Comando database:test-reference: {log.count('PASSED')} casos PASSED, código 0. "
                testing = {
                    i: fact + t
                    for i, t in enumerate(
                        [
                            "",
                            "CRUD, relaciones, scopes, eventos y reversión probados.",
                            "Migración de referencia aplicada y revertida.",
                            "Seeder de referencia insertado y cotejado.",
                            "Historial, datos de semilla y argumento de rollback verificados.",
                            "handle() configuró y ejecutó el motor real.",
                        ]
                    )
                    if i
                }
            else:
                print("ORM TESTING", result.returncode, log[-1400:], flush=True)
        rows = []
        for b in backlog({"orm", "database", "faker"}):
            if (
                not b.page.startswith(locale + "/")
                or page_filter
                and b.page.split("/", 1)[1] != page_filter
            ):
                continue
            try:
                r = await inspect_block(b, locale, app, manager, testing)
            except Exception as exc:
                r = b.result(
                    "bloqueado",
                    "Falló la preparación del consumidor local.",
                    f"{type(exc).__name__}: {str(exc)[:220] or 'consúltese la salida de la preparación de pruebas ORM'}",
                )
            rows.append(r)
        save(output, rows)
        print(locale, Counter(r["estado"] for r in rows), flush=True)
    finally:
        await manager.disconnect()
        await app.aclose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_repo", type=Path)
    parser.add_argument("--locale", choices=("en", "es"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--page")
    args = parser.parse_args()
    core = args.core_repo.resolve()
    if args.locale:
        output = args.output.resolve()
        with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
            prepare(args.locale)
            asyncio.run(localized(args.locale, output, args.page))
        return
    check_origin(core)
    with tempfile.TemporaryDirectory() as tmp:
        parts = []
        for lang in ("en", "es"):
            out = Path(tmp) / (lang + ".tsv")
            command = [
                sys.executable,
                "-X",
                "utf8",
                "-B",
                __file__,
                str(core),
                "--locale",
                lang,
                "--output",
                str(out),
            ]
            if args.page:
                command += ["--page", args.page]
            subprocess.run(command, check=True)
            parts.extend(read(out))
        save(args.output or HERE / "datos.tsv", parts)


if __name__ == "__main__":
    main()
