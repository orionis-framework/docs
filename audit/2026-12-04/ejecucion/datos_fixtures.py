"""Disposable consumer project and independent SQLite cases for the published blocks."""

import os
import shutil
import sqlite3
import sys
from importlib import import_module
from pathlib import Path
from comun import page_blocks


def project_file(filename, source):
    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".py":
        for parent in path.parents:
            if parent == Path("."):
                break
            (parent / "__init__.py").touch()
    path.write_text(source, encoding="utf-8")


def prepare(locale):
    root = Path.cwd()
    for key in list(os.environ):
        if key.startswith(
            (
                "APP_",
                "DB_",
                "QUEUE_",
                "MAIL_",
                "CACHE_",
                "SESSION_",
                "AUTH_",
                "HTTP_",
                "TESTING_",
            )
        ):
            del os.environ[key]
    os.environ.update(
        APP_ENV="testing",
        DB_CONNECTION="sqlite",
        DB_DATABASE=str(root / "primary.sqlite"),
        PYTHON_DOTENV_DISABLED="1",
        PYTHONUTF8="1",
        CACHE_STORE="memory",
        APP_KEY="base64:MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY=",
    )
    sys.path.insert(0, str(root))
    project_file(
        "bootstrap/app.py",
        "from pathlib import Path\nfrom orionis import Application\napp = Application(base_path=Path.cwd()).withRouting(console=[]).create()\n",
    )
    fixtures = [
        ("app/models/article.py", "orm/models-and-attributes", 2),
        ("app/models/product.py", "orm/factories", 2),
        ("app/models/project.py", "orm/schema-and-type-reference", 1),
        ("app/models/document.py", "orm/scopes", 1),
        ("app/models/teams.py", "orm/relationships", 1),
        ("database/factories/product_factory.py", "orm/factories", 3),
        ("database/schemas/projects_v1_schema.py", "database/schema", 8),
        ("database/migrations/m001_flags.py", "database/migrations", 1),
        ("database/seeders/default_flags_seeder.py", "database/seeders", 2),
        (
            "app/http/controllers/article_list_controller.py",
            "orm/collections-and-pagination",
            1,
        ),
        ("tests/database/test_database_reference.py", "orm/testing", 1),
        ("tests/database/fixtures/migrations/m010_entries.py", "orm/testing", 2),
        ("tests/database/fixtures/seeders/s010_entries.py", "orm/testing", 3),
        ("tests/database/test_migration_reference.py", "orm/testing", 4),
        ("app/console/commands/test_database.py", "orm/testing", 5),
    ]
    for filename, page, n in fixtures:
        project_file(filename, page_blocks(locale + "/" + page)[n - 1].code)
    (root / "database").mkdir(exist_ok=True)
    with sqlite3.connect("template.sqlite") as db:
        db.executescript("""
            CREATE TABLE products(id INTEGER PRIMARY KEY, name TEXT, price INTEGER, stock INTEGER, reserved INTEGER DEFAULT 0, active BOOLEAN, category_id INTEGER, description TEXT);
            INSERT INTO products VALUES(1,'Guide',20,5,0,1,1,'A'),(2,'Spare',40,0,1,1,1,'B'),(3,'Hidden',5,3,0,0,2,'C');
            CREATE TABLE categories(id INTEGER PRIMARY KEY,name TEXT); INSERT INTO categories VALUES(1,'Tools'),(2,'Books');
            CREATE TABLE notes(id INTEGER PRIMARY KEY,body TEXT NOT NULL); INSERT INTO notes VALUES(1,'First note');
            CREATE TABLE articles(id INTEGER PRIMARY KEY,title TEXT,status TEXT,internal_token TEXT,published BOOLEAN,created_at DATETIME,updated_at DATETIME);
            INSERT INTO articles VALUES(1,'First article','published',NULL,1,'2024-01-01','2024-01-02'),(2,'Second article','draft',NULL,0,'2024-01-01','2024-01-02');
            CREATE TABLE documents(id INTEGER PRIMARY KEY,title TEXT,status TEXT,tenant_id INTEGER,deleted_at DATETIME);
            INSERT INTO documents VALUES(1,'First','published',1,NULL),(2,'Second','draft',2,NULL),(3,'Archived','published',1,'2024-01-02');
            CREATE TABLE teams(id INTEGER PRIMARY KEY,name TEXT); INSERT INTO teams VALUES(1,'Team A'),(2,'Team B');
            CREATE TABLE players(id INTEGER PRIMARY KEY,team_id INTEGER,name TEXT); INSERT INTO players VALUES(1,1,'Ada'),(2,1,'Ben'),(3,2,'Max');
            CREATE TABLE team_profiles(id INTEGER PRIMARY KEY,team_id INTEGER,motto TEXT); INSERT INTO team_profiles VALUES(1,1,'Go');
            CREATE TABLE tags(id INTEGER PRIMARY KEY,name TEXT); INSERT INTO tags VALUES(1,'Gold'),(2,'Silver'),(3,'New');
            CREATE TABLE tag_team(team_id INTEGER,tag_id INTEGER,featured INTEGER,PRIMARY KEY(team_id,tag_id)); INSERT INTO tag_team VALUES(1,1,1),(1,2,0);
            CREATE TABLE accounts(id INTEGER PRIMARY KEY,balance INTEGER); INSERT INTO accounts VALUES(1,100),(2,50);
            CREATE TABLE audit_log(message TEXT); CREATE TABLE users(id INTEGER PRIMARY KEY,name TEXT);
            CREATE TABLE flags(id INTEGER PRIMARY KEY,name TEXT); INSERT INTO flags VALUES(1,NULL);
            CREATE TABLE items(id INTEGER PRIMARY KEY,name TEXT); INSERT INTO items VALUES(1,'initial');
            CREATE TABLE old_reports(id INTEGER);
        """)


def model_context():
    modules = {
        "app.models.article": ["Article"],
        "app.models.product": ["Product"],
        "app.models.project": ["Project", "ProjectsV1Schema"],
        "app.models.document": ["Document"],
        "app.models.teams": ["Team", "Player", "Tag", "TeamProfile"],
        "database.factories.product_factory": ["ProductFactory"],
    }
    return {
        name: getattr(import_module(m), name)
        for m, names in modules.items()
        for name in names
    }


async def fresh(manager, page, ordinal):
    await manager.disconnect()
    for name, path in [("sqlite", "primary.sqlite"), ("reporting", "reporting.sqlite")]:
        shutil.copyfile("template.sqlite", path)
        manager.addConnection(
            name,
            {"driver": "sqlite", "database": str(Path(path).resolve()), "prefix": ""},
        )
    manager.setDefaultName("sqlite")
    con = manager.connection()
    from orionis.orm import ConnectionResolver

    ConnectionResolver.setManager(manager)
    if page in {
        "database/query-builder",
        "database/joins-and-subqueries",
        "orm/models-and-attributes",
    } and ordinal in (2, 4):
        for name in ("sqlite", "reporting"):
            other = manager.connection(name)
            await other.statement("ATTACH DATABASE ':memory:' AS sales")
            await other.statement("ATTACH DATABASE ':memory:' AS catalog")
            await other.statement(
                "CREATE TABLE catalog.categories AS SELECT * FROM main.categories"
            )
            for table in ("products", "categories"):
                await other.statement(
                    f"CREATE TABLE sales.{table} AS SELECT * FROM main.{table}"
                )
    if page in {"database/column-types", "database/migrations", "database/schema"}:
        for table in {
            "database/column-types": ["products"],
            "database/migrations": ["flags"],
            "database/schema": [],
        }[page]:
            await con.statement("DROP TABLE IF EXISTS " + table)
        if page == "database/schema" and ordinal == 6:
            await con.statement("CREATE TABLE projects(id INTEGER)")
    return con
