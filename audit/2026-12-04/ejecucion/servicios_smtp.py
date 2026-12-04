"""Exercise the localized prepared-mail recipe with the same loopback aiosmtpd fixture as data/smtp_local.py.

Set ORIONIS_AUDIT_SMTP_PYTHON to a Python interpreter with aiosmtpd 1.4.6 if
the framework environment and the existing audit SMTP environment lack it.
"""

import asyncio
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from importlib.util import find_spec
import json
import os
from pathlib import Path
import sys
from tempfile import gettempdir


def receiver_python():
    if configured := os.environ.get("ORIONIS_AUDIT_SMTP_PYTHON"):
        return configured
    if find_spec("aiosmtpd"):
        return sys.executable
    audit_env = Path(gettempdir()) / "orionis-audit-20261204-smtp"
    for name in ("Scripts/python.exe", "bin/python"):
        if (interpreter := audit_env / name).is_file():
            return str(interpreter)
    raise RuntimeError(
        "Set ORIONIS_AUDIT_SMTP_PYTHON to the interpreter containing aiosmtpd 1.4.6."
    )


async def receive():
    from aiosmtpd.smtp import SMTP

    sessions = []
    captured = []
    connections = 0

    class Inbox:
        async def handle_DATA(self, server, session, envelope):
            if session not in sessions:
                sessions.append(session)
            mime = BytesParser(policy=policy.default).parsebytes(
                envelope.original_content
            )
            captured.append(
                [
                    envelope.mail_from,
                    envelope.rcpt_tos,
                    str(mime["Message-ID"]),
                    str(mime["Subject"]),
                    mime.get_content().strip(),
                ]
            )
            return "250 recorded on loopback"

    def protocol():
        nonlocal connections
        connections += 1
        return SMTP(Inbox())

    loop = asyncio.get_running_loop()
    async with await loop.create_server(protocol, "127.0.0.1", 0) as server:
        print(server.sockets[0].getsockname()[1], flush=True)
        await asyncio.to_thread(sys.stdin.readline)
    print(
        json.dumps(
            {
                "connections": connections,
                "sessions": len(sessions),
                "messages": captured,
            }
        ),
        flush=True,
    )


async def smtp_recipe(fn, app) -> str:
    """Invoke the exact localized function with two synthetic MIME messages."""
    from orionis.mail.entities.prepared import PreparedMail
    from orionis.mail.entities.smtp_settings import SmtpSettings

    instance = await asyncio.create_subprocess_exec(
        receiver_python(),
        "-X",
        "utf8",
        "-B",
        str(Path(__file__).resolve()),
        "--receive",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        port = await asyncio.wait_for(instance.stdout.readline(), 10)
        if not port.strip().isdigit():
            raise RuntimeError(
                "Unable to start the audit SMTP receiver: "
                + (await instance.stderr.read()).decode(errors="replace")[:350]
            )
        settings = SmtpSettings.fromConfig(
            {
                "host": "127.0.0.1",
                "port": int(port),
                "encryption": "none",
                "timeout": 5,
            }
        )
        batch = []
        expected = []
        for label in ("first", "second"):
            message = EmailMessage(policy=policy.SMTP)
            sender = "application@example.invalid"
            target = f"{label}@example.invalid"
            key = f"<{label}@example.invalid>"
            subject = f"Audit {label}"
            content = f"Body {label}"
            message["From"], message["To"] = sender, target
            message["Message-ID"], message["Subject"] = key, subject
            message.set_content(content)
            batch.append(
                PreparedMail(
                    message_id=key,
                    sender=sender,
                    recipients=(target,),
                    mime=message.as_bytes(),
                    smtp_utf8=False,
                )
            )
            expected.append([sender, [target], key, subject, content])
        assert await fn(settings, ()) == ()
        results = await asyncio.wait_for(fn(settings, tuple(batch)), 12)
        assert len(results) == 2
        for result, prepared in zip(results, batch, strict=True):
            assert result.status.value == "accepted"
            assert result.mailer == "notifications" and result.driver == "smtp"
            assert result.message_id == prepared.message_id
            assert result.accepted_recipients == prepared.recipients
            assert not result.rejected_recipients
        stdout, stderr = await asyncio.wait_for(instance.communicate(b"\n"), 8)
        assert instance.returncode == 0, stderr.decode(errors="replace")
        assert json.loads(stdout) == {
            "connections": 1,
            "sessions": 1,
            "messages": expected,
        }
        return "El lote vacío devolvió (). El receptor SMTP en loopback recibió dos sobres y sus MIME en orden en una única sesión, sin TLS ni credenciales. Los dos MailResult confirmaron IDs, destinatarios aceptados, mailer y driver."
    finally:
        if instance.returncode is None:
            instance.kill()
            await instance.wait()


if __name__ == "__main__" and sys.argv[1:] == ["--receive"]:
    asyncio.run(receive())
