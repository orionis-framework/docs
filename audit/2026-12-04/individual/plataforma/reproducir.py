"""Run the platform evidence probes against Orionis v1.10.3 in temporary directories."""

import argparse
import csv
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

PROBES = Path(__file__).resolve().parent
sys.path.insert(0, str(PROBES.parents[1]))
from repetir import RELEASE, check_origin, git


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "core_repo",
        type=Path,
        help="Framework Git checkout containing the release tag.",
    )
    parser.add_argument("--output", type=Path, default=PROBES.parent / "plataforma.tsv")
    args = parser.parse_args()
    core_repo = args.core_repo.resolve()
    source = check_origin(core_repo)
    for entry in (
        git(core_repo, "ls-tree", "-r", "--name-only", RELEASE, "config")
        .decode()
        .splitlines()
    ):
        if entry.endswith(".py"):
            actual = (source / entry).read_bytes().replace(b"\r\n", b"\n")
            expected = git(core_repo, "show", f"{RELEASE}:{entry}")
            if actual != expected:
                raise ValueError(
                    f"Configuration template differs from {RELEASE}: {entry}"
                )
    with TemporaryDirectory() as folder:
        env = dict(
            os.environ,
            PYTHONPATH=str(source),
            ORIONIS_DOCS_PROBE_DIR=folder,
            ORIONIS_DOCS_PROBE_OUTPUT=str(args.output.resolve()),
            PYTHONUTF8="1",
            PYTHONDONTWRITEBYTECODE="1",
        )
        with (PROBES.parents[1] / "elementos.tsv").open(encoding="utf8") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                if row["símbolo"].startswith("env "):
                    env.pop(row["símbolo"].removeprefix("env "), None)
        env.pop("PYTHONOPTIMIZE", None)
        for probe in (
            "introspeccion",
            "configuracion",
            "componentes",
            "aplicacion",
            "ensamblar",
        ):
            subprocess.run(
                [sys.executable, "-X", "utf8", "-B", PROBES / (probe + ".py")],
                cwd=folder,
                env=env,
                check=True,
            )


if __name__ == "__main__":
    main()
