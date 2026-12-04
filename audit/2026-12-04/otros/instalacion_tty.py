"""Interact with the real Windows console through a temporary pywinpty installation."""

from queue import Queue, Empty
import shutil
import sys
from threading import Thread
from time import monotonic

from instalacion_base import ANSI


def terminal(args, cwd, env, work, mode, log):
    dep = work / "pty"
    if str(dep) not in sys.path:
        sys.path.insert(0, str(dep))
    from winpty import PtyProcess

    args = [shutil.which(args[0], path=env["PATH"]), *args[1:]]
    assert args[0], args
    terminal_env = dict(env, TERM="xterm-256color")
    p = PtyProcess.spawn(args, cwd=str(cwd), env=terminal_env, dimensions=(48, 130))
    stream = Queue()

    def reader():
        try:
            while True:
                text = p.read(8192)
                if not text:
                    break
                stream.put(text)
        except (OSError, EOFError):
            pass

    thread = Thread(target=reader, daemon=True)
    thread.start()
    output = ""
    last = 0
    sent = 0
    start = monotonic()
    try:
        while monotonic() - start < 540:
            try:
                data = stream.get(timeout=0.25)
                output += data
                if "\x1b[6n" in data:
                    p.write("\x1b[1;1R")
            except Empty:
                pass
            elapsed = monotonic()
            if not p.isalive() and stream.empty():
                break
            if mode == "packages" and not sent and "cancels" in output:
                p.write("0\r")
                sent = 1
            if (
                mode == "wizard"
                and elapsed - last > 1
                and ("?" in output or "stack" in output.lower())
            ):
                # The documented Blank wizard accepts Enter for each default.
                p.write("\r")
                last = elapsed
                sent += 1
        if p.isalive():
            raise TimeoutError("el terminal no completó el asistente")
        thread.join(2)
        while not stream.empty():
            output += stream.get()
        status = p.exitstatus
        if status not in (None, 0):
            raise RuntimeError(f"terminal exit {status}: {ANSI.sub('', output)[-700:]}")
        if mode == "packages":
            assert sent and "canceled" in output.lower()
        return ANSI.sub("", output), sent
    finally:
        if p.isalive():
            p.terminate(force=True)
        log.write_text(ANSI.sub("", output), encoding="utf8")
