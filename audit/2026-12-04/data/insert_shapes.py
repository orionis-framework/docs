"""Reproduce the documented 1.10.3 SQLite multi-row insert behavior."""

import asyncio
from pathlib import Path
import sys


async def check(source: Path) -> None:
    sys.path.insert(0, str(source))
    import orionis
    from orionis.database.connection import Connection
    from orionis.database.exceptions import QueryException
    from orionis.metadata.framework import VERSION
    from orionis.orm import Integer, String
    from orionis.orm.query.expressions import InsertPlan, SelectPlan
    from orionis.orm.schema import TableDefinition

    if VERSION != "1.10.3" or Path(orionis.__file__).resolve().parent != source / "orionis":
        raise ValueError("Supply the framework source directory for v1.10.3.")
    table = TableDefinition(
        name="notes",
        columns={"id": Integer().primary(), "body": String().nullable()},
    )
    connection = Connection("audit", {"driver": "sqlite", "database": ":memory:"})
    try:
        await connection.createTable(table)
        for rows in (
            [{"id": 1}, {"id": 2, "body": "late field"}],
            [{"id": 3}, {"id": 4, "unknown": "late field"}],
        ):
            result = await connection.insert(InsertPlan(table=table, values=rows))
            assert result.row_count == 2
        try:
            await connection.insert(InsertPlan(table=table, values=[{"id": 5, "body": "first"}, {"id": 6}]))
        except QueryException:
            pass
        else:
            raise AssertionError("Expected QueryException when row 2 omits body.")
        saved = await connection.select(SelectPlan(table))
        assert sorted((row["id"], row["body"]) for row in saved) == [(1,None),(2,None),(3,None),(4,None)]
        print("SQLite 1.10.3: reproduced later-column omission and reverse-order failure.")
    finally:
        await connection.disconnect()


if __name__ == "__main__":
    asyncio.run(check(Path(sys.argv[1]).resolve()))
