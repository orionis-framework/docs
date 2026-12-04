"""Receive the bilingual mail example via SMTP over a fresh loopback socket."""
import argparse
import asyncio
from contextlib import chdir
from email import policy
from email.parser import BytesParser
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch


async def receive():
    from aiosmtpd.smtp import SMTP

    class Inbox:
        async def handle_DATA(self, server, session, envelope):
            Path("message.eml").write_bytes(envelope.original_content)
            return "250 message captured"

    loop = asyncio.get_running_loop()
    async with await loop.create_server(lambda: SMTP(Inbox()), "127.0.0.1", 0) as listener:
        print(listener.sockets[0].getsockname()[1], flush=True)
        await asyncio.to_thread(sys.stdin.readline)


async def send(locale, port):
    from orionis import Application
    from orionis.metadata import VERSION

    assert VERSION == "1.10.3"
    pages = Path(__file__).resolve().parents[3] / "src/content/docs" / locale
    config = (pages / "mail/configuration.md").read_text("utf-8")
    blocks = re.findall(r"^```dotenv\n(.*?)^```", config, re.M | re.S)
    local, = [s for s in blocks if "MAIL_HOST=127.0.0.1" in s and "MAIL_PORT=1025" in s]
    Path(".env").write_text(local.replace("MAIL_PORT=1025", f"MAIL_PORT={port}"), "utf-8")
    page = (pages / "mail.md").read_text("utf-8")
    controller = re.search(r"^```python\n(.*?)^```", page, re.M | re.S)[1]
    namespace = {}
    # Apply the SMTP variant given immediately below this file-transport example.
    exec(controller.replace('Mail.mailer("file")', 'Mail.mailer("smtp")'), namespace)
    app = Application(base_path=Path.cwd()).create()
    await app.boot()
    try:
        import json
        result = await namespace["WelcomeMailController"]()()
        payload = json.loads(result.getBody())
        assert payload["status"] == "accepted" and payload["message_id"], payload
        message = BytesParser(policy=policy.default).parsebytes(Path("message.eml").read_bytes())
        assert message["Subject"] == "Welcome" and message["To"].addresses[0].addr_spec == "ana@example.com"
        assert message.get_body(preferencelist=("plain",)).get_content().strip() == "Welcome, Ana."
        print(locale, "SMTP accepted; recipient, subject and MIME text verified on loopback")
    finally:
        await app.aclose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receive", action="store_true")
    parser.add_argument("--smtp-python", type=Path)
    parser.add_argument("locale", nargs="?", choices=("en", "es"))
    args = parser.parse_args()
    if args.receive:
        asyncio.run(receive())
    else:
        if not args.smtp_python or not args.locale:
            parser.error("Specify --smtp-python (interpreter with aiosmtpd) and en or es.")
        script = Path(__file__).resolve()
        standalone = args.smtp_python.resolve()
        env = {k: v for k, v in os.environ.items() if k in {
            "SYSTEMROOT", "TEMP", "TMP", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "PATH", "COMSPEC"}}
        with TemporaryDirectory() as tmp, chdir(tmp), patch.dict(os.environ, env, clear=True):
            with subprocess.Popen([standalone, "-B", str(script), "--receive"], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True) as server:
                try:
                    asyncio.run(send(args.locale, int(server.stdout.readline())))
                finally:
                    server.communicate("\n", timeout=15)

