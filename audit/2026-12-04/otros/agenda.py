"""Run the Spanish installation guide's scheduler worker with a registered finishing task."""

from pathlib import Path
import shlex
import subprocess
from tempfile import TemporaryDirectory

import orionis
import psutil

from comun_otros import HERE, ROOT, page_blocks, save
from plataforma_cli import environment, file, fixtures
from repetir import check_origin


COMMAND = """from asyncio import get_running_loop
from pathlib import Path
from orionis.console.base import BaseCommand
from orionis.console.contracts.schedule import ISchedule


class ScheduledWitnessCommand(BaseCommand):
    signature = "audit:tick"
    description = "Record one tick and close this temporary scheduler"

    async def handle(self, schedule: ISchedule) -> int:
        Path("audit-tick").write_text("tick", encoding="utf8")
        get_running_loop().call_soon(schedule.shutdown)
        return 0
"""


def agenda_instalacion(b, core=None):
    assert (b.page, b.ordinal) == ("es/getting-started/installation", 18)
    args = shlex.split(b.code)
    assert args == ["uv", "run", "python", "-B", "reactor", "schedule:work"]
    source = Path(core) if core else Path(orionis.__file__).resolve().parents[1]
    with TemporaryDirectory() as temp:
        project = Path(temp)
        fixtures(project, source, b, "schedule:work")
        file(project, "app/console/commands/scheduled_witness_command.py", COMMAND)
        with (project / "app/console/scheduler.py").open(
            "a", encoding="utf8"
        ) as scheduler:
            scheduler.write(
                "\n    async def onShutdown(self, event):\n"
                "        from pathlib import Path\n"
                '        Path("audit-closed").write_text("shutdown", encoding="utf8")\n'
            )
        with subprocess.Popen(
            args,
            cwd=project,
            env=environment(project, source),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf8",
            errors="replace",
        ) as worker:
            try:
                output, _ = worker.communicate(timeout=65)
            except subprocess.TimeoutExpired:
                parent = psutil.Process(worker.pid)
                processes = [parent, *parent.children(recursive=True)]
                for process in reversed(processes):
                    try:
                        process.kill()
                    except psutil.NoSuchProcess:
                        pass
                psutil.wait_procs(processes, timeout=5)
                raise
        assert worker.returncode == 0, (worker.returncode, output[-500:])
        assert (project / "audit-tick").read_text("utf8") == "tick"
        assert (project / "audit-closed").read_text("utf8") == "shutdown"
    return b.result(
        "ejecutado",
        "uv run python -B reactor schedule:work ejecutó audit:tick; el trabajo escribió tick y solicitó "
        "el cierre de la agenda. El listener onShutdown escribió shutdown y el proceso terminó con código 0.",
    )


if __name__ == "__main__":
    source = check_origin(ROOT.parent / "framework")
    block = page_blocks("es/getting-started/installation")[17]
    result = agenda_instalacion(block, source)
    save(HERE / "agenda.tsv", [result])
    print(result["evidencia"])
