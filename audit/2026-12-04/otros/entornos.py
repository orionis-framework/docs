"""Load each localized dotenv file with the tagged loader and its actual consumers."""

import ast
from collections import defaultdict
from contextlib import chdir
from io import StringIO
import os
from pathlib import Path
from runpy import run_path
from secrets import token_hex
from tempfile import TemporaryDirectory
from unittest.mock import patch
from dotenv import dotenv_values
from comun_otros import HERE, ROOT, seleccionar, save
from repetir import check_origin, git, RELEASE


def main():
    source = check_origin(ROOT.parent / "framework")
    from orionis.environment import Env

    files = sorted((source / "config").glob("*.py"))
    calls = defaultdict(list)
    for file in files:
        assert file.read_bytes().replace(b"\r\n", b"\n") == git(
            ROOT.parent / "framework", "show", f"{RELEASE}:config/{file.name}"
        ).replace(b"\r\n", b"\n")
        for node in ast.walk(ast.parse(file.read_text("utf-8"))):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "get"
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "Env"
                and node.args
                and isinstance(node.args[0], ast.Constant)
            ):
                calls[node.args[0].value].append((file, node.lineno))
    rows = []
    with TemporaryDirectory() as tmp, chdir(tmp):
        for b in seleccionar("operacion"):
            if b.lang != "dotenv":
                continue
            raw = dotenv_values(stream=StringIO(b.code))
            with patch.dict(os.environ, {}, clear=True):
                Path(".env").write_text(b.code, encoding="utf-8")
                assert Env.reload() and set(raw) == set(Env.all()), (b.page, b.ordinal)
                assert all(
                    os.environ[k] == v and Env.get(k) == Env.all()[k]
                    for k, v in raw.items()
                )
                types = {key: type(Env.get(key)).__name__ for key in raw}
                placeholder = (
                    raw.get("APP_KEY") == "REPLACE_WITH_YOUR_EXISTING_APPLICATION_KEY"
                )
                if placeholder or "APP_KEY" not in raw:
                    os.environ["APP_KEY"] = token_hex(16)
                target = sorted({file for key in raw for file, line in calls[key]})
                touched = set()
                original = Env.get

                def probe(key, default=None):
                    touched.add(key)
                    return original(key, default)

                failures = []
                with patch.object(Env, "get", side_effect=probe):
                    for file in target:
                        classes = [
                            c
                            for name, c in run_path(str(file)).items()
                            if name.startswith("Bootstrap") and isinstance(c, type)
                        ]
                        assert classes
                        for cls in classes:
                            try:
                                cls()
                            except (
                                TypeError,
                                ValueError,
                                RuntimeError,
                                AttributeError,
                            ) as exc:
                                failures.append(
                                    f"{file.name} {type(exc).__name__}: {exc}"
                                )
                known = {key for key in raw if calls[key]}
                if missing := known - touched:
                    failures.append(
                        "Claves no consultadas: " + ", ".join(sorted(missing))
                    )
                custom = set(raw) - known
                if "APP_URL" in custom:
                    security = (
                        source / "orionis/foundation/config/http/entitites/security.py"
                    )
                    assert 'Env.get("APP_URL")' in security.read_text("utf-8")
                    custom.remove("APP_URL")
                if custom and "/environment" not in b.page:
                    failures.append(
                        "Sin consumidor en config/: " + ", ".join(sorted(custom))
                    )
                evidence = (
                    "Env.reload y Env.get en .env aislado: "
                    + ", ".join(k + "=" + v for k, v in types.items())
                    + "."
                )
                if target:
                    evidence += (
                        " Constructores del tag: "
                        + ", ".join(f.name for f in target)
                        + "."
                    )
                if placeholder:
                    evidence += " Centinela APP_KEY sustituido por una clave efímera de 32 bytes según el paso adyacente."
                if "APP_URL" in raw:
                    evidence += " APP_URL: orionis/foundation/config/http/entitites/security.py."
                if failures:
                    print(b.page, b.ordinal, " | ".join(failures), flush=True)
                rows.append(
                    b.result(
                        "parcial" if failures else "ejecutado",
                        evidence,
                        " | ".join(failures),
                    )
                )
    save(HERE / "entornos.tsv", rows)


if __name__ == "__main__":
    main()
