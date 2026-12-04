"""Utilities for running installation commands in disposable projects."""

import os
import re
import shlex
import shutil
import subprocess

from comun_otros import seleccionar
from reactor_otros import BLANK as BLANK, commands

TAG = "67444ea556b98819d42b33dc518e9d6279882e70"
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


def own(b):
    mod = b.page.split("/")[1]
    return (
        b.lang in {"bash", "sh", "shell"}
        and (
            mod in {"contribute", "getting-started"}
            or (
                mod in {"storage", "database"}
                and ("packages" in b.code or "uv add" in b.code)
            )
        )
        and not commands(b)
    )


def cohort():
    return [b for b in seleccionar("operacion") if own(b)]


def argv(line):
    return shlex.split(line)


def environment(home):
    env = os.environ.copy()
    for name in (
        "VIRTUAL_ENV",
        "CONDA_PREFIX",
        "UV_PROJECT_ENVIRONMENT",
        "PYTHONPATH",
        "UV_TOOL_DIR",
        "UV_TOOL_BIN_DIR",
    ):
        env.pop(name, None)
    bins = home / ".uv-tool-bin"
    bins.mkdir(parents=True, exist_ok=True)
    env.update(
        UV_TOOL_DIR=str(home / ".uv-tools"),
        UV_TOOL_BIN_DIR=str(bins),
        PATH=str(bins) + os.pathsep + env["PATH"],
        UV_NO_PROGRESS="1",
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONUTF8="1",
        PYTHONIOENCODING="utf-8",
        NO_COLOR="1",
        NO_PROXY="localhost,127.0.0.1,::1",
        PYTHONUNBUFFERED="1",
        GIT_TERMINAL_PROMPT="0",
    )
    return env


def run(args, cwd, env, *, timeout=240, stdin="", log=None):
    executable = shutil.which(args[0], path=env.get("PATH"))
    if not executable:
        raise FileNotFoundError(args[0])
    out = subprocess.run(
        [executable, *args[1:]],
        cwd=cwd,
        env=env,
        input=stdin,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout,
        encoding="utf8",
        errors="replace",
    )
    msg = ANSI.sub("", out.stdout)
    if log:
        log.write_text(msg, encoding="utf8")
    return out.returncode, msg


def require(args, cwd, env, **kwargs):
    status, msg = run(args, cwd, env, **kwargs)
    if status:
        why = msg.strip().splitlines()[-10:]
        raise RuntimeError(
            f"exit {status} de {' '.join(args)}: " + " / ".join(why)[-1050:]
        )
    return msg


def checkout(repo, ref, target, env):
    target.mkdir(parents=True)
    for args in (
        ["git", "init", "-q"],
        ["git", "config", "core.autocrlf", "false"],
        ["git", "fetch", "--quiet", "--depth=1", str(repo), ref],
        ["git", "checkout", "-q", "--detach", "FETCH_HEAD"],
    ):
        require(args, target, env)
    actual = require(["git", "rev-parse", "HEAD"], target, env).strip()
    assert actual == ref
    return target
