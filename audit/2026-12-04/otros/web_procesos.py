"""Hacer que los procesos del navegador pertenezcan al proyecto temporal en Windows."""

from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import os
import subprocess


@contextmanager
def scoped_process_tree(proc):
    if os.name != "nt":
        yield
        return
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    job = kernel.CreateJobObjectW(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if not kernel.AssignProcessToJobObject(job, int(proc._handle)):
            raise ctypes.WinError(ctypes.get_last_error())
        yield
    finally:
        kernel.TerminateJobObject(job, 0)
        kernel.CloseHandle(job)


def run_child(argv, cwd, env):
    with subprocess.Popen(argv, cwd=cwd, env=env) as proc:
        with scoped_process_tree(proc):
            status = proc.wait()
        if status:
            raise subprocess.CalledProcessError(status, argv)
