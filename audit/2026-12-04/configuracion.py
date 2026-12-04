"""Check .env precedence and the HTTP client configuration tables without network I/O."""
import ast
from contextlib import chdir
from dataclasses import fields
import os
from pathlib import Path
import re
from runpy import run_path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import orionis
from orionis.environment import Env
from orionis.foundation.config.http_client import HttpClientConfig
from orionis.metadata import VERSION

DOCS = Path(__file__).resolve().parents[2] / "src/content/docs"


def check_application_tables():
    from orionis import Application, metadata
    from orionis.foundation.config.startup import Configuration
    from orionis.foundation.contracts.directory import IDirectory
    from orionis.foundation.directory import Directory

    app = Application(base_path=Path.cwd()).create()
    directory = Directory(app)
    settings = Configuration()
    for locale in ("en", "es"):
        pages = DOCS / locale
        paths = (pages / "application/paths-and-caching.md").read_text("utf-8")
        rows = re.findall(r"^\| `(\w+)\(\)` \| `(\w+)` \| `([^`]+)`", paths, re.M)
        assert {name for name, _, _ in rows} == IDirectory.__abstractmethods__
        for name, key, value in rows:
            assert getattr(directory, name)() == app.path(key) == Path.cwd() / value, (name, key, value)
        native = (pages / "application/configuration.md").read_text("utf-8")
        table = native.split('<a id="configuration-sections">')[1].split('<a id=')[0]
        pairs = re.findall(r"^\| `(\w+)` \| `(\w+)`", table, re.M)
        assert {name for name, _ in pairs} == {field.name for field in fields(settings)}
        for name, entity in pairs:
            assert type(getattr(settings, name)).__name__ == entity
        description = (pages / "utilities/metadata.md").read_text("utf-8")
        names = re.findall(r"^\| `([A-Z_]+)` \|", description, re.M)
        assert set(names) == set(metadata.__all__)
        for name in names:
            value = getattr(metadata, name)
            assert value == getattr(metadata.framework, name)
            assert isinstance(value, tuple if name == "PYTHON_REQUIRES" else str)
        print(f"{locale}: {len(rows)} paths, {len(pairs)} configuration sections, {len(names)} metadata entries")


def check():
    assert VERSION == "1.10.3"
    root = Path(orionis.__file__).resolve().parents[1]
    template = run_path(str(root / "config/http_client.py"))["BootstrapHttpClient"]
    policy = HttpClientConfig()
    for loc in ("en", "es"):
        page = (DOCS / loc / "http-client/configuration.md").read_text("utf-8")
        rows = re.findall(r"^\| `(\w+)` \| `(HTTP_CLIENT_\w+)` \| `([^`]+)`", page, re.M)
        assert {name for name, _, _ in rows} == {f.name for f in fields(policy)}
        for name, key, raw in rows:
            assert key == "HTTP_CLIENT_" + name.upper()
            assert ast.literal_eval(raw) == getattr(policy, name) == getattr(template(), name)
        value = re.search(r"HTTP_CLIENT_READ_TIMEOUT=(float:[\d.]+)", page)[1]
        with patch.dict(os.environ, {"HTTP_CLIENT_READ_TIMEOUT": value}):
            assert HttpClientConfig().read_timeout == template().read_timeout == 2.5
    file = Path(".env")
    file.write_text("REPORT_REGION=east\nREPORT_BARE\nREPORT_EMPTY=\n", "utf-8")
    for option in ("1", "TrUe", "T", "YES", "y", "0"):
        overrides = {"REPORT_REGION": "west", "REPORT_EMPTY": "before", "REPORT_BARE": "keep",
                     "PYTHON_DOTENV_DISABLED": option}
        with patch.dict(os.environ, overrides):
            assert Env.reload()
            assert Env.get("REPORT_REGION") == ("east" if option == "0" else "west")
            assert Env.get("REPORT_BARE") == "keep"
            assert os.environ["REPORT_EMPTY"] == ("" if option == "0" else "before")
            assert Env.get("REPORT_EMPTY", "fallback") == (None if option == "0" else "before")
            assert Env.all()["REPORT_REGION"] == "east" and Env.all()["REPORT_BARE"] is None
    print(f"Orionis {VERSION} at {root}: 14 settings per language, two config classes, six reload modes passed")
    check_application_tables()


if __name__ == "__main__":
    environment = {k: v for k, v in os.environ.items() if not k.startswith("HTTP_CLIENT_")}
    with patch.dict(os.environ, environment, clear=True), TemporaryDirectory() as tmp, chdir(tmp):
        check()

