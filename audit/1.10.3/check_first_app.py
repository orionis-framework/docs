"""Install the pinned Blank skeleton and exercise the manual over loopback HTTP."""

import json
import os
import re
import shutil
import signal
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app_environment import app_environment

DOCS = Path(__file__).resolve().parents[2] / "src/content/docs"
SKELETON = "https://github.com/orionis-framework/skeleton.git"
REVISION = "ce85880200c99768451c79b4e4c886ac345cffed"


def blocks(page, language):
    """Read the code fences for one language in page order."""
    pattern = rf"^```{language}\n(.*?)^```[ \t]*$"
    return re.findall(
        pattern, page.read_text(encoding="utf-8"), re.MULTILINE | re.DOTALL
    )


def block(page, language, marker):
    """Read the unique code fence containing the requested declaration."""
    (result,) = [source for source in blocks(page, language) if marker in source]
    return result


def write_examples(root, lang):
    """Install examples from a translation into the disposable project."""
    docs = DOCS / lang
    quick = docs / "getting-started/quick-start.md"
    local = docs / "localization/application-and-views.md"
    log = docs / "logging/writing-logs.md"
    files = {
        "app/http/controllers/greeting_controller.py": block(
            quick, "python", "class GreetingController"
        ),
        "app/http/controllers/localized_greeting_controller.py": block(
            local, "python", "class LocalizedGreetingController"
        ),
        "app/http/controllers/localized_report_controller.py": block(
            local, "python", "class LocalizedReportController"
        ),
        "app/http/controllers/import_status_controller.py": block(
            log, "python", "class ImportStatusController"
        ),
        "resources/lang/es/dashboard.json": block(local, "json", "Informes"),
        "resources/lang/en/dashboard.json": block(local, "json", "Reports"),
        "resources/views/reports/localized.html": block(local, "html", "<!"),
        "routes/web.py": block(quick, "python", "Route.get")
        + "\n"
        + block(local, "python", "localized.reports"),
        "routes/api.py": block(log, "python", 'Route.get("/imports'),
        "tests/unit/test_price.py": block(
            docs / "testing/writing-and-running-tests.md", "python", "def final_price"
        ),
        "prepare_locales.py": block(local, "python", "path.stat().st_size"),
        "report_failure.py": block(
            docs / "exceptions/handling-exceptions.md", "python", "asyncio.run(main())"
        ),
        "sample_data.py": block(docs / "faker.md", "python", "code = fake.bothify"),
    }
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    for guide in ("cases-and-decorators", "dependency-injection"):
        for index, case in enumerate(blocks(docs / f"testing/{guide}.md", "python")):
            name = f"test_{guide.replace('-', '_')}_{index}.py"
            (root / "tests/unit" / name).write_text(case, encoding="utf-8")
    settings = blocks(docs / "logging/configuration.md", "python")
    rotation = block(
        docs / "logging/rotation-and-lifecycle.md", "python", "daily.getSuffix(moment)"
    )
    (root / "check_logging.py").write_text(
        "\n\n".join([*settings, rotation]), encoding="utf-8"
    )


def check_http(root, python, env):
    """Exercise health, controller injection, localization, views and logging."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    def request(path, accept="application/json"):
        target = Request(f"http://127.0.0.1:{port}{path}", headers={"Accept": accept})
        with urlopen(target, timeout=3) as response:
            data = response.read()
            return json.loads(data) if accept == "application/json" else data.decode()

    with (root / "server.log").open("w", encoding="utf-8") as output:
        worker = subprocess.Popen(
            [
                python,
                "-B",
                "reactor",
                "serve",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--no-reload",
            ],
            cwd=root,
            env=env,
            stdout=output,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
        )
        try:
            deadline = time.monotonic() + 45
            while True:
                try:
                    request("/up")
                    break
                except URLError:
                    if worker.poll() is not None or time.monotonic() >= deadline:
                        raise
                    time.sleep(0.15)
            greeting = request("/greeting")
            assert greeting["message"] == "Hello" and greeting["app"]
            assert request("/greeting/es")["greeting"] == "Hola Ada"
            assert request("/report-summary/en")["reports"] == "3 reports"
            assert "Informes" in request("/reports/es", "text/html")
            try:
                request("/greeting/fr")
            except HTTPError as error:
                assert error.code == 404
            else:
                raise AssertionError("Unsupported locale did not return 404")
            assert request("/imports/42/status") == {"import_id": 42, "status": "ready"}
        finally:
            if worker.poll() is None:
                try:
                    worker.send_signal(
                        signal.CTRL_BREAK_EVENT if os.name == "nt" else signal.SIGINT
                    )
                    worker.wait(timeout=15)
                except (OSError, subprocess.TimeoutExpired):
                    worker.terminate()
                    worker.wait(timeout=10)
    assert any(
        "event=import-status-requested import_id=42" in file.read_text("utf-8")
        for file in (root / "storage/logs").rglob("*.log")
    )


def check_translation(lang):
    """Install a clean application and exercise one translation in isolation."""
    env = {**app_environment(), "UV_LINK_MODE": "copy"}
    with tempfile.TemporaryDirectory(prefix="Orionis docs ") as tmp:
        root = Path(tmp)

        def run(*args, quiet=False):
            subprocess.run(
                args,
                cwd=root,
                env=env,
                check=True,
                stdout=subprocess.DEVNULL if quiet else None,
            )

        run("git", "init", "--quiet")
        run("git", "fetch", "--quiet", "--depth", "1", SKELETON, REVISION)
        run("git", "checkout", "--quiet", "--detach", "FETCH_HEAD")
        shutil.copyfile(root / ".env.reference", root / ".env")
        run("uv", "add", "--python", "3.14", "orionis==1.10.3")
        python = root / (
            ".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python"
        )
        run(
            python,
            "-c",
            "from orionis.metadata import VERSION; assert VERSION == '1.10.3'",
        )
        run(python, "-B", "reactor", "key:generate", quiet=True)
        run(python, "-B", "reactor", "test", "--verbosity", "1")
        write_examples(root, lang)
        run(python, "-B", "prepare_locales.py")
        run(python, "-B", "sample_data.py")
        run(python, "-B", "check_logging.py")
        receipt = subprocess.check_output(
            [python, "-B", "report_failure.py"], cwd=root, env=env, encoding="utf-8"
        )
        assert "True" in receipt.splitlines()
        run(
            python,
            "-B",
            "reactor",
            "test",
            "--start-dir",
            "tests/unit",
            "--verbosity",
            "1",
        )
        check_http(root, python, env)
        print(
            f"{lang}: tests, health, JSON, locale selection, rendered view, 404 and log entry verified"
        )


if __name__ == "__main__":
    for language in ("en", "es"):
        check_translation(language)
