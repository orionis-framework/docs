"""Verify the tagged parser factory, its protocol consumers and both public examples."""

import argparse
import ast
import inspect
from pathlib import Path
import re
import subprocess
import sys
from typing import get_type_hints

AUDIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIT))
from repetir import DOCS, RELEASE, check_origin, git


def main(repo):
    release = check_origin(repo)
    from orionis.support.formatter.serializer import Parser
    from orionis.support.formatter.exceptions.parser import ExceptionParser
    from orionis.support.formatter.exceptions.contracts.parser import IExceptionParser

    tests = "tests/support/formatter/test_serializer.py"
    assert (release / tests).read_bytes().replace(b"\r\n", b"\n") == git(
        repo, "show", f"{RELEASE}:{tests}"
    )
    subprocess.run(
        [
            sys.executable,
            "-X",
            "utf8",
            "-B",
            "reactor",
            "test",
            "--start-dir",
            "tests/support/formatter",
            "--file-pattern",
            "test_serializer.py",
            "--no-panel",
            "--verbosity",
            "1",
        ],
        cwd=release,
        check=True,
    )

    # The nominal subclass is the only source consumer of the protocol in this tag.
    references = (
        git(repo, "grep", "-l", "-w", "IExceptionParser", RELEASE, "--", "orionis")
        .decode()
        .splitlines()
    )
    assert {r.split(":", 1)[1] for r in references} == {
        "orionis/support/formatter/exceptions/parser.py",
        "orionis/support/formatter/exceptions/contracts/parser.py",
    }
    tree = ast.parse(
        (release / "orionis/support/formatter/serializer.py").read_text("utf-8")
    )
    method = next(
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.FunctionDef) and n.name == "exception"
    )
    returns = [n.value for n in ast.walk(method) if isinstance(n, ast.Return)]
    assert len(returns) == 1 and ast.unparse(returns[0]) == "ExceptionParser(exception)"
    assert get_type_hints(Parser.exception)["return"] is ExceptionParser
    assert IExceptionParser in ExceptionParser.__bases__
    assert set(inspect.signature(Parser.exception).parameters) == {"exception"}
    parsed = Parser.exception(ValueError("invalid quantity"))
    details = parsed.toDict()
    assert type(parsed) is ExceptionParser
    assert set(details) == {"error_type", "error_message", "error_code", "stack_trace"}
    assert details["error_type"] == "ValueError" and parsed.toDict() is details
    for lang in ("en", "es"):
        manual = git(repo, "show", f"{RELEASE}:orionis/support/docs/{lang}/facades-and-runtime-utilities.md")
        description = manual.decode("utf-8").splitlines()[66]
        assert all(term in description for term in ("Parser.exception(error)", "ExceptionParser", "toDict()"))
        guide = (
            DOCS
            / "src/content/docs"
            / lang
            / "utilities/extensions/runtime-utilities.md"
        )
        blocks = re.findall(
            r"^```python\n(.+?)^```[ \t]*$", guide.read_text("utf-8"), re.M | re.S
        )
        (example,) = (
            b
            for b in blocks
            if "from orionis.support.formatter.serializer import Parser" in b
        )
        exec(compile(example, str(guide), "exec"), {})
    print(
        "Fábrica, tipo devuelto, claves, identidad del diccionario y ejemplos EN/ES comprobados."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_repo", type=Path)
    main(parser.parse_args().core_repo.resolve())
