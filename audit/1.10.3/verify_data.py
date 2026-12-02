"""Run examples from the data and services guides with the installed Orionis 1.10.3."""

import argparse
import ast
import asyncio
import json
import os
import re
import subprocess
import sys
from contextlib import AsyncExitStack, chdir
from email import policy
from email.parser import BytesParser
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import UUID

from app_environment import app_environment

MANUAL = Path(__file__).resolve().parents[2] / "src/content/docs"
FENCES = re.compile(
    r"^ *\x60{3}python[ \t]*\n(.*?)^ *\x60{3}[ \t]*$", re.MULTILINE | re.DOTALL
)


def snippets(locale, guide):
    return FENCES.findall(
        (MANUAL / locale / (guide + ".md")).read_text(encoding="utf-8")
    )


def example(locale, page, name):
    (source,) = [
        block
        for block in snippets(locale, page)
        if re.search(rf"^(?:class|def|async def) {name}\b", block, re.MULTILINE)
    ]
    namespace = {}
    # Execute the example exactly as it appears in the checked-out manual.
    exec(compile(source, f"{locale}/{page}:{name}", "exec"), namespace)  # noqa: S102
    return namespace[name]


def write(path, content):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def check_declarations(locale):
    """Evaluate the in-memory SQL examples without executing a terminal query."""
    from orionis.support.facades import DB

    count = 0
    for guide in (
        "database/column-types",
        "database/schema-modifiers",
        "database/query-plans",
        "database/query-filters",
        "database/joins-and-subqueries",
    ):
        for block in snippets(locale, guide):
            tree = ast.parse(block)
            if not any(
                isinstance(item, (ast.Assign, ast.Assert)) for item in tree.body
            ):
                continue
            # The query chapters import DB at the start and reuse it in later blocks.
            exec(compile(tree, f"{locale}/{guide}", "exec"), {"DB": DB})  # noqa: S102
            count += 1
    print(f"{locale}: evaluated {count} schema, filter, join and query-plan blocks.")


async def workflows(locale):
    from app.jobs.process_record_job import ProcessRecordJob
    from bootstrap.app import app
    from orionis.database.contracts.connection_manager import IConnectionManager
    from orionis.hashing.contracts import IHashManager
    from orionis.queues.contracts.manager import IQueueManager
    from orionis.support.facades import DB, Cache, Hash, Queue, Storage

    await app.boot()
    async with AsyncExitStack() as cleanup:
        cleanup.push_async_callback(app.aclose)
        connections = await app.make(IConnectionManager)
        cleanup.push_async_callback(connections.disconnect)
        manager = await app.make(IQueueManager)
        cleanup.push_async_callback(manager.close)
        check_declarations(locale)
        assert await example(locale, "database", "check_sqlite")() == 3
        seeded = await example(locale, "database/raw-queries", "prepare_demo")()
        assert seeded["rows"] == [{"id": 1, "body": "First note"}]
        read_note = example(locale, "orm", "read_note")
        assert await read_note(1) == "First note"
        assert await read_note(99) is None
        response = await example(locale, "database", "NoteController")().index()
        assert json.loads(response.getBody()) == {"notes": seeded["rows"]}

        cached = await example(locale, "cache", "CacheExampleController")()()
        assert json.loads(cached.getBody()) == {"products": 42}
        count_notes = example(locale, "cache/caching-values", "count_notes")
        assert await count_notes() == 1
        await DB.table("notes").insert({"body": "Second note"})
        assert await count_notes() == 1
        assert await Cache.delete("notes:count")
        assert await count_notes() == 2

        name = UUID("550e8400-e29b-41d4-a716-446655440000")
        path = await example(locale, "storage", "save_report")(name, b"hello")
        assert path == f"reports/{name}.txt"
        assert await Storage.disk("local").file(path).read() == b"hello"
        report = await example(locale, "storage", "ReportController")().store()
        assert json.loads(report.getBody()) == {"path": "reports/42.txt", "size": 12}

        queued = await example(locale, "queues", "RecordController")().store(17)
        assert json.loads(queued.getBody())["job_id"]
        assert b"17" in await Storage.disk("local").file("records/17.txt").read()
        await manager.migrate()
        job_id = (
            await Queue.dispatch(ProcessRecordJob(18))
            .onConnection("database")
            .onQueue("records")
        )
        assert (
            job_id and not await Storage.disk("local").file("records/18.txt").exists()
        )
        assert (
            await example(locale, "queues/execution-modes", "drain_records")(manager)
            == 1
        )
        assert b"18" in await Storage.disk("local").file("records/18.txt").read()

        message = await example(locale, "mail", "WelcomeMailController")()()
        result = json.loads(message.getBody())
        assert result["message_id"] and result["status"] == "stored"
        (eml,) = Path("storage/mail").rglob("*.eml")
        mime = BytesParser(policy=policy.default).parsebytes(eml.read_bytes())
        assert mime["To"].addresses[0].addr_spec == "ana@example.com"
        assert mime["From"].addresses[0].addr_spec == "guide@example.com"
        assert mime["Subject"] == "Welcome"
        assert "Welcome, Ana." in mime.get_body(preferencelist=("plain",)).get_content()

        assert (
            example(locale, "cryptography/encryption", "recover_note")("private note")
            == "private note"
        )
        candidates = example(locale, "cryptography/hashing", "check_candidates")
        assert await candidates("sample-password", "another-password") == (True, False)
        decrypted = await example(
            locale,
            "cryptography/encryption/encrypting-values",
            "EncryptionPreviewController",
        )()()
        assert json.loads(decrypted.getBody())["restored"] == "private note"
        hashing = await app.make(IHashManager)
        encode = example(
            locale, "cryptography/hashing/password-storage", "encode_password"
        )
        password_hash = await encode(hashing, "sample-password")
        assert await Hash.check("sample-password", password_hash)
        assert not await Hash.check("another-password", password_hash)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("locale", choices=("en", "es"))
    locale = parser.parse_args().locale
    if version("orionis") != "1.10.3":
        raise SystemExit("Install orionis==1.10.3 to reproduce this audit.")
    with (
        patch.dict(os.environ, app_environment(), clear=True),
        TemporaryDirectory() as workspace,
        chdir(workspace),
    ):
        sys.path.insert(0, workspace)
        os.environ.update(
            {
                "APP_KEY": os.urandom(16).hex(),
                "APP_CIPHER": "AES-256-GCM",
                "DB_CONNECTION": "sqlite",
                "DB_DATABASE": str(Path.cwd() / "local.sqlite"),
                "QUEUE_CONNECTION": "sync",
                "CACHE_STORE": "file",
                "CACHE_FILE_PATH": str(Path.cwd() / "cache"),
                "FILESYSTEM_DISK": "local",
                "LOCAL_PATH": str(Path.cwd() / "private"),
                "MAIL_MAILER": "file",
                "MAIL_FROM_ADDRESS": "guide@example.com",
                "MAIL_FILE_PATH": str(Path.cwd() / "storage/mail"),
                "HASH_DRIVER": "argon2",
            }
        )
        for directory in (
            "app/jobs",
            "app/console/commands",
            "bootstrap",
            "tests/database",
        ):
            write(directory + "/__init__.py", "")
        write("app/__init__.py", "")
        write("tests/__init__.py", "")
        write(
            "bootstrap/app.py",
            "from pathlib import Path\nfrom orionis import Application\n"
            "app = Application(base_path=Path.cwd()).withRouting(console=[]).create()\n",
        )
        (job,) = [
            s for s in snippets(locale, "queues") if "class ProcessRecordJob(" in s
        ]
        write("app/jobs/process_record_job.py", job)
        blocks = snippets(locale, "orm/testing")
        for path, name in [
            ("test_database_reference.py", "TestDatabaseReference"),
            ("fixtures/migrations/m010_entries.py", "CreateReferenceEntries"),
            ("fixtures/seeders/s010_entries.py", "ReferenceEntriesSeeder"),
            ("test_migration_reference.py", "TestMigrationReference"),
        ]:
            (block,) = [s for s in blocks if f"class {name}(" in s]
            write("tests/database/" + path, block)
        asyncio.run(workflows(locale))
        subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                "-B",
                "-c",
                "from orionis.console.cli import main; raise SystemExit(main())",
                "test",
                "--start-dir",
                "tests/database",
                "--file-pattern",
                "test_*reference.py",
                "--no-panel",
            ],
            check=True,
        )
        print(
            f"{locale}: Database, ORM, cache, storage, sync/SQLite queues, mail and cryptography passed."
        )


if __name__ == "__main__":
    main()
