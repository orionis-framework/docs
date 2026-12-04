"""Ejecutar en PowerShell el aprovisionamiento de Python y el lock del proyecto Blank."""

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import tomllib


def exercise(b, blank, work):
    root = work / "volume"
    project = root / "Apps/Orionis/current"
    install_dir = root / "Apps/Orionis/python"
    launcher_dir = root / "bin"
    copied_uv = root / "Tools/uv/uv.exe"
    copied_uv.parent.mkdir(parents=True)
    project.mkdir(parents=True)
    launcher_dir.mkdir()
    source = Path(shutil.which("uv.exe")).resolve()
    shutil.copyfile(source, copied_uv)
    assert copied_uv.read_bytes() == source.read_bytes()
    for name in ("uv.lock", "pyproject.toml"):
        shutil.copyfile(blank / name, project / name)
    lock = (project / "uv.lock").read_bytes()
    versions = {
        row["name"]: row["version"]
        for row in tomllib.loads(lock.decode("utf8"))["package"]
    }
    assert versions["orionis"] == "1.10.3"
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith("UV_")
        and key.upper() not in {"PYTHONPATH", "VIRTUAL_ENV", "CONDA_PREFIX"}
    }
    env.update(
        UV_PYTHON_BIN_DIR=str(launcher_dir),
        UV_PYTHON_NO_REGISTRY="1",
        UV_PYTHON_INSTALL_REGISTRY="false",
        UV_MANAGED_PYTHON="true",
        UV_PROJECT_ENVIRONMENT=str(project / ".venv"),
        UV_CACHE_DIR=str(work.parent / "uv-cache"),
        UV_NO_PROGRESS="1",
        PYTHONUTF8="1",
        PYTHONDONTWRITEBYTECODE="1",
    )
    code = b.code.replace("C:\\Tools", str(root / "Tools")).replace(
        "C:\\Apps", str(root / "Apps")
    )
    native = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            "$ErrorActionPreference='Stop'\n" + code,
        ],
        cwd=work,
        env=env,
        text=True,
        encoding="utf8",
        errors="replace",
        capture_output=True,
        timeout=300,
    )
    assert not native.returncode, (native.stdout + native.stderr)[-510:]
    interpreter = project / ".venv/Scripts/python.exe"
    assert interpreter.is_file() and str(interpreter).lower() in native.stdout.lower()
    probe = "import sys,granian,orionis,json;from importlib.metadata import version;print(json.dumps([sys.version.split()[0],sys.base_prefix,sys.executable,version('granian'),version('orionis')]))"
    observed = json.loads(
        subprocess.check_output(
            [interpreter, "-B", "-c", probe], env=env, text=True, encoding="utf8"
        )
    )
    py, origin, venv, granian, orionis = observed
    assert py.startswith("3.14.") and Path(origin).resolve().is_relative_to(
        install_dir.resolve()
    )
    assert Path(venv).resolve() == interpreter.resolve()
    assert orionis == versions["orionis"] and granian == versions["granian"]
    assert (project / "uv.lock").read_bytes() == lock
    uv = subprocess.check_output([copied_uv, "--version"], env=env, text=True).split()[
        1
    ]
    return b.result(
        "ejecutado",
        f"PowerShell ejecutó el bloque con uv {uv} copiado al volumen temporal. Python {py} procedió del árbol privado, y el entorno Blank importó Granian {granian} y Orionis {orionis}. uv sync --locked conservó el lock {sha256(lock).hexdigest()[:16]}. El directorio de enlaces era temporal y el registro de Windows estaba desactivado.",
    )
