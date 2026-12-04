"""SQL de referencia independiente y comprobaciones semánticas para las consultas literales."""

import ast
from collections import Counter

from orionis.orm.query.expressions import SelectPlan
from orionis.orm.schema.table import TableDefinition
from orionis.support.facades import DB

from datos_esquemas import column_type, modifier


def setup_database(connection):
    connection.executescript("""
    CREATE TABLE products(id INTEGER PRIMARY KEY, name TEXT, price NUMERIC, active INTEGER, stock INTEGER, reserved INTEGER, description TEXT, category_id INTEGER);
    CREATE TABLE categories(id INTEGER PRIMARY KEY, name TEXT, parent_id INTEGER);
    CREATE TABLE users(id INTEGER PRIMARY KEY, email TEXT UNIQUE);
    INSERT INTO users(email) VALUES('registered@example.com');
    INSERT INTO products VALUES
    (1,'Orionis kit',10,1,3,1,NULL,1),(2,'pro demo',100,0,1,3,'demo',1),
    (3,'plain',9,1,0,0,'other',2),(4,'Kit',101,0,0,1,NULL,9),
    (5,'Orionis pro',11,1,0,1,'extra',NULL),(6,'Spare',0,0,2,0,NULL,0);
    INSERT INTO categories VALUES(1,'Orionis kit',NULL),(2,'Stationery',1),(8,'unused',2);
    """)


FILTERS = {
    2: "active = 1 AND stock > 0",
    3: "active = 1 OR stock > 0",
    4: "active = 1 AND id IN (1, 2, 3)",
    5: "active = 1 OR id IN (1, 2, 3)",
    6: "active = 1 AND id NOT IN (1, 2, 3)",
    7: "active = 1 OR id NOT IN (1, 2, 3)",
    8: "active = 1 AND description IS NULL",
    9: "active = 1 OR description IS NULL",
    10: "active = 1 AND description IS NOT NULL",
    11: "active = 1 OR description IS NOT NULL",
    12: "price BETWEEN 10 AND 100",
    13: "price NOT BETWEEN 10 AND 100",
    14: "name LIKE '%orionis%'",
    15: "name NOT LIKE '%orionis%'",
    16: "LOWER(name) LIKE '%orionis%'",
    17: "LOWER(name) NOT LIKE '%orionis%'",
    18: "name LIKE 'Orionis%'",
    19: "name LIKE '%kit'",
    20: "name LIKE '%pro%'",
    21: "name REGEXP '^Orionis'",
    22: "stock >= reserved",
    23: "stock >= reserved",
    24: "price >= 10",
    25: "price >= 10",
}


def reference_sql(section, n):
    if section == "query-filters":
        if n in FILTERS:
            return "SELECT * FROM products WHERE " + FILTERS[n]
        return "SELECT category_id FROM products GROUP BY category_id HAVING " + (
            "COUNT(*) > 1" if n == 28 else "category_id > 0"
        )
    if n == 3:
        return "SELECT id, (SELECT MAX(price) FROM products) FROM products"
    if n in (4, 5, 6, 7):
        pred = "NOT EXISTS" if n in (6, 7) else "EXISTS"
        first = {5: "p.id = 4 OR ", 7: "p.id = 1 OR "}.get(n, "")
        return f"SELECT p.id, p.category_id FROM products p WHERE {first}{pred} (SELECT c.id FROM categories c WHERE c.id = p.category_id)"
    if 8 <= n <= 15:
        join_type = {
            8: "INNER",
            9: "LEFT",
            10: "RIGHT",
            11: "FULL",
            12: "CROSS",
            13: "INNER",
            14: "LEFT",
            15: "RIGHT",
        }[n]
        source = (
            "(SELECT id, name FROM categories)" if n in (13, 14, 15) else "categories"
        )
        field = "c.id" if n == 12 else "c.name"
        on = "" if n == 12 else " ON p.category_id = c.id"
        return f"SELECT p.id, {field} FROM products p {join_type} JOIN {source} c{on}"
    if n in (16, 17):
        return (
            "SELECT name FROM products UNION "
            + ("ALL " if n == 17 else "")
            + "SELECT name FROM categories"
        )
    raise ValueError((section, n))


def same_rows(rows, reference, sql):
    expected = reference.execute(sql).fetchall()
    actual = [
        tuple(row.values()) if isinstance(row, dict) else tuple(row) for row in rows
    ]
    assert Counter(actual) == Counter(expected), (sql, actual, expected)
    return len(expected)


def compare_condition(conditions, n):
    keys = [(c.first, c.operator, c.second, c.boolean) for c in conditions]
    expected = [("p.category_id", "=", "c.id", "and")]
    if n == 19:
        expected.append(("p.category_id", "=", "c.parent_id", "or"))
    assert keys == expected
    return ", ".join(f"{link} {a} {op} {v}" for a, op, v, link in keys)


async def query_block(block, section, ns, reference):
    query, n = ns["query"], block.ordinal
    if section == "joins-and-subqueries" and n >= 18:
        conditions = query if n == 20 else query.conditions()
        return block.result(
            "declaración",
            "JoinClause contiene, en orden, " + compare_condition(conditions, n) + ".",
        )
    sql = reference_sql(section, n)
    compiled = " ".join(query.toSql().split())
    assert compiled.upper().startswith("SELECT ")
    rows = await query.get()
    count = same_rows(rows.all(), reference, sql)
    if (
        section == "query-filters"
        and n in {23, 25, 27}
        or section == "joins-and-subqueries"
        and n in {5, 7}
    ):
        plan = query.toPlan()
        clause = (
            plan.havings if n == 27 and section == "query-filters" else plan.wheres
        )[-1]
        assert clause.boolean == "or"
    witness = ""
    if section == "joins-and-subqueries" and n in {4, 5, 6, 7}:
        expected_ids = {4: [1, 2, 3], 5: [1, 2, 3, 4], 6: [4, 5, 6], 7: [1, 4, 5, 6]}[n]
        actual_ids = sorted(row["id"] for row in rows.all())
        assert actual_ids == expected_ids
        assert reference.execute(
            "SELECT COUNT(*) FROM products WHERE category_id=8"
        ).fetchone() == (0,)
        witness = f" Ids de producto {actual_ids}. La categoría 1 tiene productos y la categoría 8 carece de ellos; el producto 4 apunta a la categoría ausente 9."
    return block.result(
        "ejecutado",
        f"SQL compilado: {compiled}. SQLite devolvió {count} filas. Sus valores y multiplicidades coincidieron con la consulta de referencia: {sql}.{witness}",
    )


async def plan_block(block, ns, connection, reference):
    n = block.ordinal
    if n == 1:
        assert (
            "app_products" in ns["sql"]
            and "?" in ns["sql"]
            and ns["debug_sql"].rstrip().endswith("= 1")
        )
        assert ns["plan"].wheres[0].value == 1
        return block.result(
            "ejecutado",
            "El SELECT con prefijo app_products contiene ?; la variante literal termina con = 1 y el plan conserva 1.",
        )
    if n in {3, 4, 5, 6, 7, 8, 9, 22, 23}:
        count = sum(
            isinstance(node, ast.Assert) for node in ast.walk(ast.parse(block.code))
        )
        assert count > 0
        return block.result(
            "ejecutado", f"Pasaron las {count} aserciones literales de {block.heading}."
        )
    plan = SelectPlan(table=TableDefinition(name="products"))
    if n == 10:
        plan.columns = (ns["expression"],)
        sql = "SELECT price * 2 AS double_price FROM products"
    elif n == 11:
        plan.columns = (ns["column"],)
        sql = "SELECT (SELECT MAX(price) FROM products) AS maximum_price FROM products"
    elif n == 12:
        plan.wheres.append(ns["condition"])
        sql = "SELECT * FROM products WHERE price >= 10"
    elif n == 13:
        plan.orders.append(ns["order"])
        sql = "SELECT * FROM products ORDER BY id DESC"
    elif n == 14:
        plan.aggregate = ns["aggregate"]
        sql = "SELECT SUM(price) FROM products"
    elif n in (15, 16):
        from orionis.orm.query.expressions import JoinExpression, JoinType

        plan.alias = "p"
        plan.columns = ("p.id", "c.name")
        plan.joins.append(
            ns["join"]
            if n == 16
            else JoinExpression(
                JoinType.INNER,
                TableDefinition(name="categories"),
                alias="c",
                conditions=[ns["condition"]],
            )
        )
        sql = (
            "SELECT p.id, c.name FROM products p "
            + ("LEFT" if n == 16 else "INNER")
            + " JOIN categories c ON p.category_id = c.id"
        )
    elif n == 17:
        plan.columns = ("id",)
        plan.unions.append(ns["union"])
        sql = "SELECT id FROM products UNION ALL SELECT id FROM products"
    elif n == 18:
        plan = ns["plan"]
        sql = "SELECT id, name FROM products WHERE price >= 10 ORDER BY id LIMIT 10"
    elif n in (19, 20, 21):
        async with connection.transaction():
            if n == 19:
                await connection.insert(ns["plan"])
                value = await connection.select(
                    "SELECT name, price FROM products WHERE name='Book'"
                )
                assert value == [{"name": "Book", "price": 10}]
                await connection.statement("DELETE FROM products WHERE name='Book'")
                observation = (
                    "InsertPlan guardó una fila Book, price=10, confirmada con SELECT."
                )
            elif n == 20:
                await connection.update(ns["plan"])
                assert (
                    await connection.select("SELECT price FROM products WHERE id=1")
                ) == [{"price": 12}]
                await connection.statement("UPDATE products SET price=10 WHERE id=1")
                observation = (
                    "UpdatePlan cambió a 12 el precio de id=1, confirmado con SELECT."
                )
            else:
                before = await connection.select("SELECT * FROM products WHERE id=1")
                await connection.delete(ns["plan"])
                assert len(before) == 1 and not await connection.select(
                    "SELECT id FROM products WHERE id=1"
                )
                await connection.statement(
                    "INSERT INTO products VALUES (:id,:name,:price,:active,:stock,:reserved,:description,:category_id)",
                    before[0],
                )
                observation = "DeletePlan eliminó la fila id=1; se comprobó antes y después con SELECT."
        return block.result("ejecutado", observation)
    else:
        raise ValueError(n)
    rows = await connection.select(plan)
    count = same_rows(rows, reference, sql)
    if n in (13, 18):
        assert [tuple(row.values()) for row in rows] == reference.execute(
            sql
        ).fetchall()
    return block.result(
        "ejecutado",
        f"El plan que contiene la estructura del ejemplo produjo {count} filas, con los mismos valores que {sql}.",
    )


async def database_case(block, connection, reference):
    section = block.page.split("/")[-1]
    ns = {"DB": DB}
    try:
        exec(compile(block.code, f"{block.page}:{block.line}", "exec"), ns)
        if section == "column-types":
            return column_type(block, ns)
        if section == "schema-modifiers":
            return modifier(block, ns)
        if section == "query-plans":
            return await plan_block(block, ns, connection, reference)
        return await query_block(block, section, ns, reference)
    except Exception as err:
        raise RuntimeError(
            f"{block.page} #{block.ordinal} ({block.heading}): {err!r}"
        ) from err
