"""Run the trusted provider examples in each translation of the Faker reference."""

import re
from contextlib import chdir
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory


def main() -> None:
    """Execute each example after its own page's model and factory declaration."""
    if version("orionis") != "1.10.3" or version("Faker") != "40.54.0":
        raise SystemExit("Use Orionis 1.10.3 with Faker 40.54.0 from its lockfile.")
    docs = Path(__file__).resolve().parents[2] / "src/content/docs"
    fence = re.compile(r"^```python\n(.*?)^```\s*$", re.MULTILINE | re.DOTALL)
    errors = []
    with TemporaryDirectory() as tmp, chdir(tmp):
        for language in ("en", "es"):
            count = 0
            for page in sorted((docs / language / "faker/reference").glob("*.md")):
                contents = page.read_text(encoding="utf-8")
                setup, *examples = list(fence.finditer(contents))
                namespace = {"__name__": "__main__"}
                # Run only the checked-out manual's provider reference in a temporary directory.
                exec(compile(setup[1], str(page), "exec"), namespace)  # noqa: S102
                for example in examples:
                    line = contents.count("\n", 0, example.start(1)) + 1
                    try:
                        exec(compile(example[1], str(page), "exec"), namespace.copy())  # noqa: S102
                    except Exception as exc:  # noqa: BLE001 - collect failures across all providers
                        errors.append(
                            f"{page.relative_to(docs)}:{line}: {type(exc).__name__}: {exc}"
                        )
                    count += 1
            if count != 682:
                errors.append(f"{language}: expected 682 examples, found {count}")
            print(f"{language}: {count} provider examples")
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    main()
