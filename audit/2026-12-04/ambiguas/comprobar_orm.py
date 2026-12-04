"""Check the four ORM decisions against the release and both published examples."""

import argparse
import asyncio
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from repetir import DOCS, RELEASE, check_origin, git


def verify_plans(team, player):
    from orionis.database import Connection
    from orionis.orm import InvalidQueryException
    from orionis.orm.query import WhereType
    from orionis.orm.query.expressions import COLUMNLESS_WHERE_TYPES, SUPPORTED_OPERATORS

    for language in ("en", "es"):
        page = (DOCS / "src/content/docs" / language / "database/query-plans.md").read_text("utf-8")
        for name in ("SUPPORTED_OPERATORS", "COLUMNLESS_WHERE_TYPES"):
            fragment = page.split(f"### `{name}`", maxsplit=1)[1]
            code = re.search(r"^```python\n(.*?)^```$", fragment, re.M | re.S)[1]
            exec(compile(code, f"{language}/database/query-plans/{name}", "exec"), {})

    assert type(SUPPORTED_OPERATORS) is frozenset and len(SUPPORTED_OPERATORS) == 12
    connection = Connection("inspect", {"driver": "sqlite", "database": ":memory:"})
    for operator in SUPPORTED_OPERATORS:
        plan = team.query().where("name", " " + operator.upper() + " ", "Ada").toPlan()
        assert plan.wheres[0].operator == operator
        assert "WHERE" in connection.toSql(plan)
    try:
        team.query().where("name", "invalid", "Ada")
    except InvalidQueryException:
        pass
    else:
        raise AssertionError("Builder accepted an unlisted operator")

    assert type(COLUMNLESS_WHERE_TYPES) is frozenset
    plan = (
        team.query()
        .where(lambda query: query.where("id", 1))
        .whereRaw("1 = 1")
        .whereExists(player.query().select("id"))
        .whereNotExists(player.query().select("id"))
        .where("name", "Ada")
        .toPlan()
    )
    clauses = {clause.where_type: clause for clause in plan.wheres}
    assert clauses.keys() == COLUMNLESS_WHERE_TYPES | {WhereType.BASIC}
    assert all(clauses[kind].column == "" for kind in COLUMNLESS_WHERE_TYPES)
    assert clauses[WhereType.BASIC].column == "name"
    sql = connection.toSql(plan).upper()
    assert sql.count("EXISTS") == 2 and "NOT" in sql and "1 = 1" in sql


async def verify_relations(team, player):
    import orionis.orm as orm
    import orionis.orm.relations as relations
    from orionis.orm.relations.has_one_or_many import HasOneOrManyRelation
    from orionis.orm.relations.mixin import RelationsMixin
    from orionis.support.types.collection import Collection

    for cls in (HasOneOrManyRelation, RelationsMixin):
        assert getattr(relations, cls.__name__) is cls
        assert cls.__name__ in relations.__all__ and cls.__name__ not in orm.__all__
    parent = team()
    assert isinstance(parent, RelationsMixin)
    assert not parent.relationLoaded("participants")
    assert parent.setRelation("participants", None) is parent
    assert parent.relationLoaded("participants") and parent.getRelation("participants", "missing") is None
    assert parent.getRelation("other", "missing") == "missing"
    one = parent.hasOne(player)
    many = parent.hasMany(player)
    assert isinstance(one, HasOneOrManyRelation) and isinstance(many, HasOneOrManyRelation)
    assert type(one) is relations.HasOneRelation and type(many) is relations.HasManyRelation
    assert type(one).create is type(many).create is HasOneOrManyRelation.create
    assert await one.getResults() is None
    result = await many.getResults()
    assert isinstance(result, Collection) and len(result) == 0
    assert not isinstance(player().belongsTo(team), HasOneOrManyRelation)


def verify_tag_cases(source, core_repo):
    cases = [
        ("tests/orm/relations/test_package.py", "testPublicExportsResolveToTheirOwningModules", 1),
        ("tests/orm/relations/test_pivot_regressions.py", "testDeclaredRelationAnnotationsResolveAtRuntime", 1),
        ("tests/orm/relations/test_has_one_or_many.py", "testCreateAutoLinksForeignKey", 2),
        ("tests/orm/query/test_base_builder.py", "testUnsupportedOperatorIsRejected", 1),
        ("tests/orm/query/test_base_builder.py", "testWhereRawBindsItsParameters", 1),
        ("tests/orm/query/test_base_builder.py", "testWhereExistsCorrelatesWithTheOuterQuery", 1),
        ("tests/orm/query/test_base_builder.py", "testWhereNotExistsIsTheComplement", 1),
        ("tests/database/test_uuid_predicate_regressions.py", "testNestedAliasedPredicateUsesItsDeclaredTextColumn", 1),
    ]
    for location, name, count in cases:
        path = Path(location)
        assert (source / path).read_bytes().replace(b"\r\n", b"\n") == git(core_repo, "show", f"{RELEASE}:{location}")
        cmd = [
            sys.executable, "-X", "utf8", "-B", "reactor", "test",
            f"--start-dir={path.parent.as_posix()}", f"--file-pattern={path.name}",
            f"--method-pattern={name}", "--verbosity=1", "--fail-fast=0", "--no-panel",
        ]
        result = subprocess.run(cmd, cwd=source, encoding="utf-8", errors="replace", capture_output=True)
        output = result.stdout + result.stderr
        if result.returncode or output.count("PASSED") != count or re.search(r"\b(FAILED|SKIPPED|ERROR)\b", output):
            raise RuntimeError(f"{name}: {output}")
        print(f"{count} PASSED {location}::{name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_repo", type=Path)
    parser.add_argument("--tag-tests", action="store_true", help="Run the selected release tests through Reactor.")
    args = parser.parse_args()
    core_repo = args.core_repo.resolve()
    source = check_origin(core_repo)
    from orionis.orm import Integer, Model, String

    class Team(Model):
        id = Integer().primary()
        name = String()
        timestamps = False

    class Player(Model):
        id = Integer().primary()
        team_id = Integer()
        timestamps = False

    verify_plans(Team, Player)
    asyncio.run(verify_relations(Team, Player))
    print("OK: 4 example blocks in EN/ES, 12 operators, 4 columnless kinds, 2 exported classes.")
    if args.tag_tests:
        verify_tag_cases(source, core_repo)


if __name__ == "__main__":
    main()

