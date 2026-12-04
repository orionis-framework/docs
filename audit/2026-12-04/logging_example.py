"""Run the documented logging controller and inspect the real daily log in a fresh app."""
import argparse
import asyncio
from contextlib import chdir
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import sys
from unittest.mock import patch

import httpx
from orionis import Application
from orionis.metadata import VERSION

DOCS = Path(__file__).resolve().parents[2] / "src/content/docs"


async def example(locale):
    assert VERSION == "1.10.3"
    page = (DOCS / locale / "logging.md").read_text("utf-8")
    controller, route = re.findall(r"^```python\n(.*?)^```", page, re.M | re.S)[:2]
    settings = re.search(r"^```dotenv\n(.*?)^```", page, re.M | re.S)[1]
    Path(".env").write_text(settings, "utf-8")
    target = Path("app/http/controllers/report_status_controller.py")
    target.parent.mkdir(parents=True)
    for folder in (Path("app"), Path("app/http"), target.parent, Path("routes")):
        folder.mkdir(exist_ok=True)
        (folder / "__init__.py").touch()
    target.write_text(controller, "utf-8")
    Path("routes/api.py").write_text(route, "utf-8")
    sys.path.insert(0, str(Path.cwd()))
    app = Application(base_path=Path.cwd()).withRouting(api="routes/api.py").create()
    incoming, outgoing = asyncio.Queue(), asyncio.Queue()
    lifespan = asyncio.create_task(app({"type": "lifespan"}, incoming.get, outgoing.put))
    try:
        await incoming.put({"type": "lifespan.startup"})
        assert (await asyncio.wait_for(outgoing.get(), 20))["type"] == "lifespan.startup.complete"
        try:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://localhost") as client:
                response = await client.get("/reports/status")
                assert response.status_code == 200 and response.json() == {"status": "ready"}, response
        finally:
            await incoming.put({"type": "lifespan.shutdown"})
            assert (await asyncio.wait_for(outgoing.get(), 20))["type"] == "lifespan.shutdown.complete"
    finally:
        if not lifespan.done():
            lifespan.cancel()
        await asyncio.gather(lifespan, return_exceptions=True)
    matches = list(Path("storage/logs").glob("daily_????-??-??.log"))
    assert any("[INFO]: event=report-status-read" in f.read_text("utf-8") for f in matches), matches
    print(f"{locale} GET /reports/status returned 200, JSON ready, daily file contained INFO record")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("locale", choices=("en", "es"))
    args = parser.parse_args()
    # A local example must never inherit a developer's application service settings.
    env = {k: v for k, v in os.environ.items() if k in {
        "PATH", "SYSTEMROOT", "TEMP", "TMP", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "COMSPEC"}}
    with TemporaryDirectory() as tmp, chdir(tmp), patch.dict(os.environ, env, clear=True):
        asyncio.run(example(args.locale))

