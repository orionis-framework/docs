"""Additional assertions for the consumer-facing side effects of data examples."""

import json

from orionis.orm import ConnectionResolver, ModelNotFoundException


async def verify_return(page, n, name, value, ns, db, observed):
    if page == "database/query-builder":
        expected = {
            22: 2,
            23: True,
            24: False,
            25: 40,
            26: 20,
            27: 30.0,
            28: 60,
            33: "Guide",
        }
        if n in expected:
            assert value == expected[n]
        if n == 34:
            assert value.all() == ["Guide", "Spare", "Hidden"]
        if n == 35:
            assert (value.total, value.page, value.perPage) == (3, 1, 15)
        if n == 32:
            assert value["id"] == 1
        if n == 31:
            assert [r["id"] for r in value] == [1, 2, 3]
    elif page == "database/connections" and n in range(4, 11):
        manager = ConnectionResolver.manager()
        if n in (4, 6, 7, 8, 9):
            assert (
                manager.getDefaultName() == "sqlite"
                and manager.configFor("sqlite")["driver"] == "sqlite"
            )
            observed.append(
                "Verificación adicional: default=sqlite y configFor('sqlite')['driver']='sqlite'."
            )
        elif n == 5:
            assert (
                manager.configFor("reporting")["database"]
                == "database/reporting.sqlite"
            )
            observed.append(
                "configFor('reporting')['database']='database/reporting.sqlite'."
            )
        elif n == 10:
            restored = manager.connection("reporting")
            assert (await restored.select("SELECT 1 AS n"))[0]["n"] == 1
            observed.append(
                "La conexión reporting se volvió a abrir y SELECT 1 devolvió 1."
            )
    elif page == "database/runtime-api":
        expected = {
            2: "sqlite",
            3: True,
            5: [{"value": 7}],
            7: 1,
            8: 1,
            9: "initial",
            10: 1,
            11: True,
            12: True,
            13: True,
            18: False,
            21: True,
            31: 1,
        }
        if n in expected:
            assert value == expected[n]
        if n == 6:
            assert value.row_count == 1 and value.last_insert_id == 2
        if n == 4:
            assert "FROM items" in value
        if n == 32:
            if name == "worker_example":
                assert value == 45
            else:
                assert value == {
                    "scalar": 7,
                    "rows": [{"value": 8}],
                    "dialect": "sqlite",
                }
    elif page == "database/query-writes" and n == 1:
        assert value == 1 and await db.select(
            "SELECT price FROM products WHERE id=1"
        ) == [{"price": 37}]
        observed.append("Precio releído: 37.")
    elif page == "database/joins-and-subqueries":
        rows = value.all()
        assert [r["category_name"] for r in rows] == (
            ["Tools", "Tools", "Books"] if n == 1 else ["Tools", "Tools"]
        )
    elif page == "orm/scopes":
        ids = [r.id for r in value]
        expected = [1, 2] if n == 4 else [1]
        assert ids == expected
        observed.append(f"IDs tras aplicar scopes: {ids}")
    elif page == "orm/relationship-operations" and name == "load_related":
        relation_name = {
            25: "players",
            31: "profile",
            33: "players",
            38: "team",
            42: "tags",
        }[n]
        assert value[0].relationLoaded(relation_name)
        cached = value[0].getRelation(relation_name)
        ids = (
            [x.id for x in cached]
            if relation_name in ("players", "tags")
            else [cached.id]
        )
        assert ids == ([1, 2] if relation_name in ("players", "tags") else [1])
        observed.append(f"getRelation('{relation_name}') → IDs {ids}")
    elif page == "orm/relationship-operations" and 15 <= n <= 19:
        rows = await db.select(
            "SELECT tag_id FROM tag_team WHERE team_id=1 ORDER BY tag_id"
        )
        ids = [r["tag_id"] for r in rows]
        expected = {15: [1, 2], 16: [1, 2, 3], 17: [2], 18: [2, 3], 19: [1, 3]}[n]
        assert ids == expected
        observed.append(f"Pivot releído: {ids}")
    elif page == "orm/soft-deletes":
        if n in (5, 6, 7):
            assert sorted(x.id for x in value) == {5: [1, 2, 3], 6: [3], 7: [1, 2]}[n]
        if n in (1, 3, 4, 8, 9, 10):
            rows = await db.select(
                "SELECT id,deleted_at IS NOT NULL AS trashed FROM documents ORDER BY id"
            )
            flags = {r["id"]: r["trashed"] for r in rows}
            expected = {
                1: {1: 1, 2: 0, 3: 1},
                3: {1: 0, 2: 0, 3: 0},
                4: {1: 0, 2: 0},
                8: {1: 0, 2: 0, 3: 0},
                9: {2: 0},
                10: {1: 1, 2: 0, 3: 1},
            }[n]
            assert flags == expected, (flags, expected)
            observed.append(f"Filas presentes y marcadas tras relectura: {flags}")
    elif page == "orm/factories" and n in (5, 6, 16, 18):
        count = (await db.select("SELECT count(*) AS n FROM products"))[0]["n"]
        assert count == 3 + {5: 20, 6: 1, 16: 2, 18: 2}[n]
        observed.append(f"Tabla products: {count} filas tras escritura.")
    elif page == "orm/model-api" and name in (
        "require_article",
        "require_published_id",
        "optional_article",
        "find_published",
    ):
        fn = ns[name]
        if name.startswith("require"):
            try:
                await fn(90000)
            except ModelNotFoundException:
                observed.append("ID ausente → ModelNotFoundException.")
            else:
                raise AssertionError("Missing model did not raise")
        else:
            assert await fn(90000) is None
            observed.append("ID ausente → None.")
    elif page == "orm":
        assert value == "First note" and await ns["read_note"](90000) is None
        observed.append("read_note(90000) → None.")


async def verify_method(page, n, name, value, obj, values, ns, db, observed):
    if hasattr(value, "getStatusCode"):
        assert 200 <= value.getStatusCode() < 300
        payload = json.loads(value.getBody())
        assert isinstance(payload, (dict, list))
    if page == "database/seeders":
        if n == 3:
            rows = await db.select(
                "SELECT count(*) AS n FROM products WHERE name='Demo product'"
            )
            assert rows == [{"n": 20}]
            observed.append("20 filas Demo product reconsultadas.")
        elif n in (1, 2, 4, 5):
            cn = values["manager"].connection("reporting") if n == 4 else db
            rows = await cn.select("SELECT name FROM flags WHERE name IS NOT NULL")
            assert rows == [{"name": "enabled"}]
            observed.append("flags releída: enabled.")
    elif page == "database/connections" and n == 3:
        assert (
            values["manager"].configFor("reporting")["database"]
            == "database/reporting.sqlite"
        )
        observed.append("reporting.database=database/reporting.sqlite después de boot.")
    elif page == "orm/collections-and-pagination" and n == 1:
        invalid = await obj(0)
        assert invalid.getStatusCode() == 400 and json.loads(invalid.getBody()) == {
            "error": "Page must be positive"
        }
        observed.append("Página 0 → HTTP 400.")
    elif page == "database/raw-queries" and n == 3:
        missing = await obj.show(90000)
        assert missing.getStatusCode() == 404
        await db.statement("DROP TABLE notes")
        invalid = await obj.show(1)
        assert invalid.getStatusCode() == 503
        observed.append("ID 90000 → HTTP 404; tabla ausente → HTTP 503.")
    elif page == "database/runtime-api" and n == 1:
        assert (
            payload["inserted_count"] == payload["changed"] == payload["deleted"] == 1
            and not payload["active_transaction"]
        )
    elif page == "database/migrations" and n in (9, 11):
        rows = await values["migrator"].status()
        assert rows == [{"migration": "m001_flags", "ran": True, "batch": 1}]
        observed.append("status(): m001_flags, ran=True, batch=1.")


def verify_values(page, n, ns, observed):
    if page == "database/configuration" and n == 2:
        mysql, sqlite = ns["mysql"], ns["sqlite"]
        assert (
            str(mysql.charset) == "utf8mb4"
            and str(mysql.collation) == "utf8mb4_unicode_ci"
        )
        assert (
            str(sqlite.journal_mode) == "WAL"
            and str(sqlite.foreign_key_constraints) == "ON"
        )
        observed[:] = [
            "MySQL: charset=utf8mb4, collation=utf8mb4_unicode_ci. SQLite: journal_mode=WAL, foreign_key_constraints=ON."
        ]
    elif page == "database/connections" and n == 1:
        assert ns["connections"].reporting.database == ":memory:"
        observed[:] = ["Connections.reporting.database = ':memory:'."]
    elif page == "orm/factories" and n == 20:
        assert ns["state"]({"stock": 2}) == {"stock": 3} and ns["entry"](3) == {
            "price": 13
        }
        observed.append("state(stock=2) → 3; entry(3) → price 13.")
    elif page == "orm/factories" and n == 8:
        assert "es_CO" in ns["result"].fake.locales
        observed.append("El catálogo del factory incluye es_CO.")
    elif page == "faker":
        if n in (9, 22):
            assert "@" in ns["value"]
        elif n == 12:
            assert 1 <= ns["value"] <= 6
        elif n in (19, 20):
            assert 1 <= ns["value"] <= 5
        elif n == 6:
            assert isinstance(ns["always_present"], str)
        elif n == 17:
            assert callable(ns["formatter"]) and "@" in ns["value"]
    elif page == "orm/schema-and-type-reference" and n == 4:
        definition = ns["TRANSLATIONS_V1"]
        assert definition.composite_primary_key == ("tenant_id", "article_id", "locale")
        assert definition.foreign_keys[0].columns == ("tenant_id", "article_id")
        observed.append(
            "Clave primaria tenant_id/article_id/locale y FK compuesta comprobadas."
        )
    elif page == "orm/schema-and-type-reference" and n == 5:
        c = ns["column"]
        assert c.name == "title" and c.is_nullable and c.length == 120
        observed.append("title, longitud 120, nullable=True.")
    elif page == "orm/model-api" and n in (16, 17, 27, 31):
        from datetime import datetime
        from uuid import UUID

        if n == 16:
            assert isinstance(ns["timestamp"], datetime)
        elif n == 17:
            assert isinstance(ns["identity"], UUID) and ns["identity"].version == 4
        elif n == 27:
            assert ns["pending"]["title"] == "Modified title"
        else:
            assert ns["changes"]["title"] == "Modified title"
    elif page == "database/commands" or page == "database/schema" and n == 7:
        assert ns["TABLE"] is None
        observed.append("TABLE=None en la plantilla generada.")
