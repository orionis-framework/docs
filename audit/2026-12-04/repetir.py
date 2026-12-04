"""Re-run selected checks from the last audit of the same release against today's pages."""
import argparse
import hashlib
import importlib.metadata
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

DOCS = Path(__file__).resolve().parents[2]
EVIDENCE = "7367c730829aa2faf6ab04917c94d57f1dcb546c"
RELEASE = "67444ea556b98819d42b33dc518e9d6279882e70"
CHECKS = {"static": "check_examples", "platform": "platform_examples", "data": "verify_data",
          "web": "check_web_examples", "faker": "check_faker"}


def git(directory, *args):
    return subprocess.check_output(["git", "-C", directory, *args])


def check_origin(core_repo):
    import orionis
    from orionis.metadata import VERSION

    source = Path(orionis.__file__).resolve().parents[1]
    if VERSION != "1.10.3" or importlib.metadata.version("orionis") != VERSION:
        raise ValueError(f"Expected Orionis 1.10.3, got {VERSION} at {source}")
    entries = git(core_repo, "ls-tree", "-r", "--full-tree", RELEASE, "orionis", "pyproject.toml")
    for entry in entries.decode().splitlines():
        meta, name = entry.split("\t", 1)
        if not name.endswith((".py", ".pyi", ".toml")):
            continue
        data = (source / name).read_bytes().replace(b"\r\n", b"\n")
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if blob != meta.split()[-1]:
            raise ValueError(f"Source differs from {RELEASE}: {name}")
    print(f"Orionis {VERSION} | {source} | {RELEASE}", flush=True)
    return source


def historical(name):
    return git(DOCS, "show", f"{EVIDENCE}:audit/1.10.3/{name}.py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core_repo", type=Path)
    parser.add_argument("check", choices=CHECKS)
    parser.add_argument("locale", nargs="?", choices=("en", "es"))
    args = parser.parse_args()
    if (args.check in {"data", "web"}) != bool(args.locale):
        parser.error("data and web require one locale; the other checks cover both.")
    source_tree = check_origin(args.core_repo.resolve())
    name = CHECKS[args.check]
    # The original helpers resolve src/content/docs from this relative location.
    location = DOCS / "audit" / "1.10.3" / (name + ".py")
    namespace = {"__file__": str(location), "__name__": "audit_helper"}
    program = compile(historical(name), str(location), "exec")
    sys.argv = [name, *([args.locale] if args.locale else [])]
    with TemporaryDirectory() as tmp:
        (Path(tmp) / "app_environment.py").write_bytes(historical("app_environment"))
        sys.path.insert(0, tmp)
        from app_environment import app_environment
        isolated = app_environment()
        for key in os.environ.keys() - isolated.keys():
            del os.environ[key]
        os.environ["PYTHONUTF8"] = "1"
        exec(program, namespace)
        if args.check != "static":
            previous = Path.cwd()
            try:
                os.chdir(tmp)
                namespace["main"]()
            finally:
                os.chdir(previous)
            return
        counts = [0, 0, 0]
        errors = []
        for page in sorted((DOCS / "src/content/docs").rglob("*.md")):
            source = page.read_text("utf-8")
            for match in namespace["FENCE"].finditer(source):
                line = source.count("\n", 0, match.start(1)) + 1
                needs_user = "from orionis.http.default.controllers.profile_controller import" in match[1]
                if needs_user:
                    # The Full application example requires app.models.user.User.
                    sys.path.insert(0, str(source_tree))
                try:
                    imports, calls = namespace["check_snippet"](
                        match[1], f"{page.relative_to(DOCS)}:{line}", errors)
                finally:
                    if needs_user:
                        sys.path.pop(0)
                counts[0] += 1
                counts[1] += imports
                counts[2] += calls
        print(f"{counts[0]} fragments, {counts[1]} explicit imports, {counts[2]} call signatures")
        if errors:
            raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    main()

