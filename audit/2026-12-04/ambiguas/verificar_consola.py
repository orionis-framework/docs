"""Reproduce consola.tsv against the v1.10.3 tag.

Run with Python 3.14 and the release dependencies using
python audit/2026-12-04/ambiguas/verificar_consola.py PATH_TO_FRAMEWORK_GIT.
The probe copies the test project from Git to a fresh temporary directory.
"""

import argparse
import asyncio
import ast
import csv
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

AUDIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIT))
from repetir import check_origin, git, RELEASE


async def application_probe():
    from orionis import Application
    from orionis.console import Console, Dumper
    from orionis.console.core.contracts.loader import ILoader
    from orionis.console.core.contracts.reactor import IReactor
    from orionis.console.core.loader import Loader
    from orionis.console.debug.contracts.dumper import IDumper
    from orionis.console.output.contracts.console import IConsole
    from orionis.console.output.contracts.executor import IExecutor
    from orionis.console.output.contracts.help_command import IHelpCommand
    from orionis.console.output.contracts.var_dumper import IVarDumper
    from orionis.console.output.executor import Executor
    from orionis.support.facades.debug import Debug

    contracts = (ILoader, IExecutor, IHelpCommand, IVarDumper)
    assert all(
        not hasattr(t, attr) for t in (Console, IConsole) for attr in ("task", "help")
    )

    def unexpected(*args, **kwargs):
        raise AssertionError(
            "A native consumer unexpectedly used a replacement contract"
        )

    app = Application(base_path=Path.cwd()).create()
    assert app.bound(IReactor) and app.bound(IDumper)
    for contract in contracts:
        assert not app.bound(contract)
        cls = type(
            f"Replacement{contract.__name__}",
            (contract,),
            dict.fromkeys(contract.__abstractmethods__, unexpected),
        )
        replacement = cls()
        app.instance(contract, replacement)
        assert await app.make(contract) is replacement
    try:
        await app.boot()
        reactor = await app.make(IReactor)
        loader = reactor._Reactor__loader
        assert type(loader) is Loader and type(reactor._Reactor__executer) is Executor
        assert await loader.load() is None
        loaded = await loader.all()
        assert "list" in loaded and await loader.get("list") is loaded["list"]
        assert type(await app.make(IDumper)) is Dumper
        assert await Debug.resolve() is await app.make(IDumper)
    finally:
        await app.aclose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_repo", type=Path)
    args = parser.parse_args()
    repo = args.core_repo.resolve()
    source = check_origin(repo)
    with (AUDIT / "ambiguas/consola.tsv").open(encoding="utf8") as stream:
        records = list(csv.DictReader(stream, delimiter="\t"))
    assert len(records) == len({r["símbolo"] for r in records}) == 25
    assert all(r["superficie"] == "C" for r in records)
    interfaces = {
        r["símbolo"].split(".")[-2]
        for r in records
        if r["símbolo"].split(".")[-2][:1].isupper()
    }
    assert interfaces == {"ILoader", "IExecutor", "IHelpCommand", "IVarDumper"}
    for row in records:
        declaration, n = row["declaración"].split(":")
        module = Path(declaration).with_suffix("").as_posix().replace("/", ".")
        name = row["símbolo"].removeprefix(module + ".").split(".")
        tree = ast.parse((source / declaration).read_text("utf8"))
        current = next(
            node
            for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == name[0]
        )
        if len(name) == 2:
            current = next(
                node for node in current.body if getattr(node, "name", None) == name[1]
            )
        assert current.lineno == int(n)
        usage, number = row["uso_en_core"].split(":")
        assert (source / usage).read_text("utf8").splitlines()[int(number) - 1].strip()
        for witness in row["prueba_del_tag"].split(" | "):
            test, case = witness.split(" ")
            path, number = test.split(":")
            declaration = git(repo, "show", f"{RELEASE}:{path}").decode("utf8")
            assert f"def {case.split('.')[-1]}(" in declaration.splitlines()[int(number) - 1]
        for lang in ("en", "es"):
            route, num = row[lang].split(":")
            page = AUDIT.parents[1] / "src/content/docs" / (route + ".md")
            assert page.read_text("utf8").splitlines()[int(num) - 1].strip()
    # Restrict the source scan to the application code, independently of tests.
    only_inheritance = {sym: [] for sym in interfaces}
    for p in (
        file for ext in ("*.py", "*.pyi") for file in (source / "orionis").rglob(ext)
    ):
        code = p.read_text("utf-8-sig")
        if not any(sym in code for sym in interfaces):
            continue
        for node in ast.walk(ast.parse(code)):
            if isinstance(node, ast.ImportFrom):
                for sym in {a.name for a in node.names} & interfaces:
                    only_inheritance[sym].append(p.relative_to(source).as_posix())
    assert only_inheritance == {
        "ILoader": ["orionis/console/core/loader.py"],
        "IExecutor": ["orionis/console/output/executor.py"],
        "IHelpCommand": ["orionis/console/output/help_command.py"],
        "IVarDumper": ["orionis/console/output/var_dumper.py"],
    }
    items = (
        "reactor",
        "app",
        "routes",
        "config",
        "bootstrap",
        "resources",
        "pyproject.toml",
        ".env.example",
        "tests/console",
    )
    data = git(repo, "archive", "--format=tar", RELEASE, *items)
    with TemporaryDirectory() as folder:
        root = Path(folder)
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
            archive.extractall(root, filter="data")
        shutil.copyfile(root / ".env.example", root / ".env")
        env = dict(
            os.environ,
            PYTHONPATH=os.pathsep.join((str(root), str(source))),
            PYTHONUTF8="1",
            PYTHONDONTWRITEBYTECODE="1",
        )
        with (AUDIT / "elementos.tsv").open(encoding="utf8") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                if row["símbolo"].startswith("env "):
                    env.pop(row["símbolo"][4:], None)
        env.pop("PYTHONOPTIMIZE", None)
        subprocess.run(
            [sys.executable, "-X", "utf8", "-B", __file__, "--application"],
            cwd=root,
            env=env,
            check=True,
        )
        for group in ("core", "output", "debug"):
            result = subprocess.run(
                [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-B",
                    "reactor",
                    "test",
                    "--start-dir",
                    f"tests/console/{group}",
                    "--no-panel",
                    "--verbosity",
                    "1",
                ],
                cwd=root,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf8",
            )
            if result.returncode:
                raise RuntimeError(result.stdout)
            passed = sum("PASSED" in line for line in result.stdout.splitlines())
            assert passed > 0
            print(f"{group}: {passed} casos aprobados")
    print("25 contratos y miembros verificados.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--application"]:
        asyncio.run(application_probe())
    else:
        main()
