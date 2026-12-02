"""Check example imports, syntax and selected executable workflows against 1.10.3."""

import ast
import inspect
import os
import re
import subprocess
import sys
from collections import Counter
from contextlib import chdir
from importlib import import_module
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2] / "src" / "content" / "docs"
SECTIONS = ("application", "console", "environment", "utilities")
FENCE = re.compile(
    r"^```(?:python|py)[ \t]*\n(.*?)^```[ \t]*$", re.MULTILINE | re.DOTALL
)
VALUE_GUIDES = {
    "collection",
    "dot-dict",
    "freeze-thaw",
    "performance-counter",
    "sentinel",
    "std-class",
    "stringable",
    "workers",
    "collections-and-strings",
    "entities-and-structures",
    "metadata",
}


def check_imports(tree, filename):
    """Resolve the Orionis imports that appear in a Python example."""
    count = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith(
            "orionis"
        ):
            module = import_module(node.module)
            for item in node.names:
                if not hasattr(module, item.name):
                    try:
                        import_module(f"{node.module}.{item.name}")
                    except ImportError as error:
                        raise AssertionError(
                            f"{filename}: {node.module}.{item.name}"
                        ) from error
                count += 1
        elif isinstance(node, ast.Import):
            for item in node.names:
                if item.name.startswith("orionis"):
                    import_module(item.name)
                    count += 1
    return count


def verify_reference_tables(directory):
    """Compare the date facade, facade index and CLI reference with the package."""
    from orionis.console.core.commands import CORE_COMMANDS
    from orionis.support import facades

    guide = (directory / "utilities/extensions/runtime-utilities.md").read_text(
        encoding="utf-8"
    )
    for name in facades.__all__:
        assert f"`{name}`" in guide, name
    signatures = re.findall(r"^\| `(\w+\(.*?\) -> [^`]+)` \|", guide, re.MULTILINE)
    checked = set()
    for signature in signatures:
        documented = ast.parse(f"def {signature.replace(r'\|', '|')}: pass").body[0]
        name = documented.name
        parameters = inspect.signature(getattr(facades.DateTime, name)).parameters
        args = documented.args
        assert [arg.arg for arg in args.args] == [
            key
            for key, p in parameters.items()
            if p.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
        ], name
        assert [arg.arg for arg in args.kwonlyargs] == [
            key
            for key, p in parameters.items()
            if p.kind is inspect.Parameter.KEYWORD_ONLY
        ], name
        assert (args.vararg.arg if args.vararg else None) == next(
            (
                key
                for key, p in parameters.items()
                if p.kind is inspect.Parameter.VAR_POSITIONAL
            ),
            None,
        ), name
        documented_defaults = [ast.literal_eval(node) for node in args.defaults]
        documented_defaults.extend(
            ast.literal_eval(node) for node in args.kw_defaults if node
        )
        assert documented_defaults == [
            p.default
            for p in parameters.values()
            if p.default is not inspect.Parameter.empty
        ], name
        checked.add(name)
    assert checked == {
        name
        for name, method in vars(facades.DateTime).items()
        if not name.startswith("_") and isinstance(method, classmethod)
    }

    index = (directory / "console/built-in-commands.md").read_text(encoding="utf-8")
    for cmd in CORE_COMMANDS:
        link = re.search(
            r"\[`" + re.escape(cmd.signature) + r"`\]\(/[^/]+/([^#)]+)#", index
        )
        assert link, cmd.signature
        page = (directory / (link[1] + ".md")).read_text(encoding="utf-8")
        for argument in cmd.arguments:
            for flag in argument.name_or_flags:
                if flag.startswith("--"):
                    assert flag in page, (cmd.signature, flag)
    return len(checked), len(CORE_COMMANDS)


def exercise_walkthrough(path):
    """Run sequential examples in the file structure used in the guide."""
    examples = FENCE.findall(path.read_text(encoding="utf-8"))
    with TemporaryDirectory() as scratch:
        project = Path(scratch)
        fixture = {
            "instances": "app/services/report_service.py",
            "modules": "app/plugins/catalog.py",
        }.get(path.stem)
        if fixture:
            target = project / fixture
            target.parent.mkdir(parents=True)
            (project / "app" / "__init__.py").touch()
            target.parent.joinpath("__init__.py").touch()
            target.write_text(examples.pop(1), encoding="utf-8")
        if path.stem == "scheduler-frequencies":
            program = (
                "import asyncio\nfrom pathlib import Path\n"
                "from orionis.foundation.application import Application\n"
                "from orionis.console.contracts import ISchedule as ScheduleContract\n\n"
                "async def run():\n"
                "    app = Application(base_path=Path.cwd()).create()\n"
                "    await app.boot()\n"
                "    try:\n"
                "        schedule = await app.make(ScheduleContract)\n"
                + "\n".join(
                    "        " + line
                    for block in examples
                    for line in block.rstrip().splitlines()
                )
                + "\n    finally:\n        await app.aclose()\n\nasyncio.run(run())\n"
            )
        else:
            examples = [
                block
                for block in examples
                if not re.fullmatch(
                    r"\s*(?:async )?def [^\n]+: \.\.\.\s*",
                    block,
                )
            ]
            program = "\n\n".join(examples)
        (project / "walkthrough.py").write_text(program, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-B", "-c", "import walkthrough"],
            cwd=project,
            check=False,
            capture_output=True,
            encoding="utf-8",
        )
        if result.returncode:
            raise AssertionError(f"{path.name}: {result.stderr}")
        return len(examples) + bool(fixture)


def exercise_configured_dates(example, dotenv):
    """Run the locale example in a new application rooted beside its dotenv."""
    with TemporaryDirectory() as scratch:
        project = Path(scratch)
        (project / ".env").write_text(dotenv, encoding="utf-8")
        (project / "snippet.py").write_text(example, encoding="utf-8")
        environment = {
            name: value
            for name, value in os.environ.items()
            if name not in {"APP_TIMEZONE", "APP_LOCALE", "PYTHON_DOTENV_DISABLED"}
        }
        subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                (
                    "import asyncio\nfrom pathlib import Path\nfrom runpy import run_path\n"
                    "from orionis.foundation.application import Application\n"
                    "async def run():\n"
                    "    app = Application(base_path=Path.cwd()).create()\n"
                    "    await app.boot()\n"
                    "    try:\n        run_path('snippet.py')\n"
                    "    finally:\n        await app.aclose()\n"
                    "asyncio.run(run())"
                ),
            ],
            cwd=project,
            env=environment,
            check=True,
        )


def main():
    """Check both translations, keeping context-dependent excerpts distinct."""
    if version("orionis") != "1.10.3":
        raise SystemExit("Install orionis==1.10.3 before running this check.")
    counts = Counter()
    failures = []
    for language in ("en", "es"):
        directory = ROOT / language
        dates, commands = verify_reference_tables(directory)
        counts["date_signatures"] += dates
        counts["command_links"] += commands
        for section in SECTIONS:
            paths = [
                directory / f"{section}.md",
                *sorted((directory / section).rglob("*.md")),
            ]
            for path in paths:
                source = path.read_text(encoding="utf-8")
                counts["pages"] += 1
                if path.stem in {
                    "abstract-classes",
                    "concrete-classes",
                    "instances",
                    "modules",
                    "scheduler-frequencies",
                }:
                    try:
                        counts["walkthrough_blocks"] += exercise_walkthrough(path)
                    except AssertionError as error:
                        failures.append(str(error))
                for match in FENCE.finditer(source):
                    example = match.group(1)
                    location = f"{path.relative_to(ROOT)}:{source.count(chr(10), 0, match.start()) + 2}"
                    try:
                        compiled = compile(
                            example,
                            location,
                            "exec",
                            flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT,
                        )
                        counts["syntax"] += 1
                        tree = ast.parse(example)
                        counts["imports"] += check_imports(tree, location)
                        has_assert = any(
                            isinstance(node, ast.Assert) for node in tree.body
                        )
                        has_import = any(
                            isinstance(node, (ast.Import, ast.ImportFrom))
                            for node in tree.body
                        )
                        is_dates = (
                            path.stem == "runtime-utilities"
                            and "import DateTime" in example
                        )
                        if is_dates and "DateTime.getLocale()" in example:
                            dotenv = re.findall(
                                r"^```dotenv\n(.*?)^```",
                                source[: match.start()],
                                re.MULTILINE | re.DOTALL,
                            )[-1]
                            exercise_configured_dates(example, dotenv)
                            counts["executed"] += 1
                        elif is_dates or (
                            path.stem in VALUE_GUIDES and has_assert and has_import
                        ):
                            namespace = {"__name__": "__main__"}
                            exec(compiled, namespace)  # noqa: S102 -- Run the repository's selected examples.
                            counts["executed"] += 1
                    except Exception as error:  # noqa: BLE001 -- Report all failing examples in one run.
                        failures.append(f"{location}: {type(error).__name__}: {error}")
    print(dict(counts))
    for failure in failures:
        print(failure, file=sys.stderr)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    with TemporaryDirectory() as scratch, chdir(scratch):
        main()
