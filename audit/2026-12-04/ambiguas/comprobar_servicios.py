"""Comprueba los cinco servicios de 1.10.3 con el entorno editable de ese tag.

Desde el worktree de documentación:
python -X utf8 -B audit/2026-12-04/ambiguas/comprobar_servicios.py ../framework
"""

import argparse
import asyncio
import os
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import get_args, get_type_hints

AUDIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AUDIT))
from repetir import DOCS, RELEASE, check_origin, git  # noqa: E402

TESTS = (
    ("tests/auth/test_context.py", "testBinding*", 2),
    ("tests/auth/test_manager.py", "testTheContextCarriesTheAuthenticatedIdentity", 1),
    (
        "tests/encrypter/test_encrypter.py",
        "testAdvertisesTheSupportedCiphersAsAFrozenSet",
        1,
    ),
    ("tests/localization/test_translator.py", "testAcceptsRegionAndScriptSubtags", 1),
    (
        "tests/test/clients/test_mcp.py",
        "testCompiledServerAndExplicitOptionsAreReused",
        1,
    ),
)


async def probes():
    from orionis.auth import AuthenticationContext, AuthException
    from orionis.auth import context as context_exports
    from orionis.auth.context import bind_auth_context, current_auth_context
    from orionis.auth.contracts import IAuthenticationContext
    from orionis.container.container import Container
    from orionis.container.context.manager import ScopeManager
    from orionis.encrypter import Encrypter
    from orionis.localization import InvalidLocaleException
    from orionis.localization.validators import validate_locale
    from orionis.mcp import MCP_PROTOCOL_VERSION, McpRequest, McpResponse, Server, Tool
    from orionis.mcp.dispatcher import TransportName
    from orionis.mcp.protocol.constants import PROTOCOL_VERSION, CLIENT_CAPABILITIES
    from orionis.mcp.transport.http import McpHttpTransport
    from orionis.mcp.transport.stdio import McpStdioTransport
    from orionis.test import McpTestClient
    import orionis

    sys.path.insert(0, str(Path(orionis.__file__).resolve().parents[1]))
    from tests.mcp.transport.test_http import TestHttpTransport
    from tests.mcp.transport.test_stdio import _Reader, _Writer

    assert {"bind_auth_context", "current_auth_context"} <= set(context_exports.__all__)
    guest = current_auth_context()
    assert guest.isGuest
    resolved = AuthenticationContext(guard="session")
    try:
        bind_auth_context(resolved)
    except AuthException:
        pass
    else:
        raise AssertionError("Se esperaba rechazo fuera del ámbito")
    async with ScopeManager() as scope:
        assert current_auth_context() is guest
        bind_auth_context(resolved)
        assert (
            current_auth_context() is resolved
            and scope[IAuthenticationContext] is resolved
        )
    assert current_auth_context() is guest

    ciphers = Encrypter.SUPPORTED_CIPHERS
    assert type(ciphers) is frozenset and ciphers == {"AES-128-GCM", "AES-256-GCM"}
    for locale in ("es-CO", "pt_BR", "zh-Hant-TW"):
        assert validate_locale(locale) == locale
    for invalid in ("es CO", "fr--CA", 42):
        try:
            validate_locale(invalid)
        except InvalidLocaleException:
            pass
        else:
            raise AssertionError(invalid)

    class ShowTransport(Tool):
        name = "show-transport"

        def handle(self, request: McpRequest) -> McpResponse:
            return McpResponse.text(request.transport)

    class ProbeServer(Server):
        name = "Transport probe"
        tools = (ShowTransport,)

    class ProbeContainer(Container):
        pass

    values = ("http", "stdio", "test")
    assert get_args(TransportName.__value__) == values
    assert get_args(get_type_hints(McpRequest)["transport"]) == values
    client = McpTestClient(ProbeContainer(), ProbeServer)
    response = await client.tool("show-transport")
    response.assertOk()
    assert response.message["result"]["content"][0]["text"] == "test"
    # Reuse the tag's ASGI/stream fixtures. Its test double for the dispatcher
    # is installed in setUp(), which this probe deliberately never invokes.
    builder = TestHttpTransport()
    params = {
        "name": "show-transport",
        "arguments": {},
        "_meta": {PROTOCOL_VERSION: MCP_PROTOCOL_VERSION, CLIENT_CAPABILITIES: {}},
    }
    data = json.dumps(
        {"jsonrpc": "2.0", "id": 17, "method": "tools/call", "params": params}
    ).encode()
    request, _, _ = builder.request(
        rpc="tools/call", body=data, headers={b"mcp-name": b"show-transport"}
    )
    dependencies = (
        client.app,
        client.dispatcher.server,
        client.dispatcher.config,
        client.dispatcher.bus,
    )
    async with client.app.beginScope():
        http_response = await McpHttpTransport(*dependencies).handle(request)
    assert http_response.getStatusCode() == 200, http_response.getBody()
    assert json.loads(http_response.getBody())["result"]["content"][0]["text"] == "http"
    reader, writer = _Reader(), _Writer()
    stdio = asyncio.create_task(McpStdioTransport(*dependencies).run(reader, writer))
    try:
        await reader.queue.put(data + b"\n")
        reply = await asyncio.wait_for(writer.queue.get(), 3)
        assert reply["result"]["content"][0]["text"] == "stdio", reply
    finally:
        await reader.queue.put(b"")
        await asyncio.wait_for(stdio, 3)


def main(repo):
    release = check_origin(repo)
    for lang in ("en", "es"):
        published = (
            f"c62e211:src/content/docs/{lang}/localization/messages-and-locales.md"
        )
        assert b"validate_locale(locale: str) -> str" in git(DOCS, "show", published)
        cipher_guide = f"{RELEASE}:orionis/encrypter/docs/{lang}/encrypting-values.md"
        assert b"for cipher in sorted(Encrypter.SUPPORTED_CIPHERS)" in git(
            repo, "show", cipher_guide
        )
    definitions = git(
        repo,
        "grep",
        "-l",
        "-w",
        "TransportName",
        RELEASE,
        "--",
        ":(glob)orionis/**/*.py",
    )
    assert definitions.decode().splitlines() == [f"{RELEASE}:orionis/mcp/dispatcher.py"]
    allowed = {
        "PATH",
        "SYSTEMROOT",
        "TEMP",
        "TMP",
        "USERPROFILE",
        "APPDATA",
        "LOCALAPPDATA",
        "COMSPEC",
    }
    env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
    env["PYTHONUTF8"] = "1"
    for file, pattern, expected in TESTS:
        assert (release / file).read_bytes().replace(b"\r\n", b"\n") == git(
            repo, "show", f"{RELEASE}:{file}"
        )
        command = [
            sys.executable,
            "-X",
            "utf8",
            "-B",
            "reactor",
            "test",
            "--start-dir",
            str(Path(file).parent),
            "--file-pattern",
            Path(file).name,
            "--method-pattern",
            pattern,
            "--no-panel",
            "--verbosity",
            "1",
        ]
        result = subprocess.run(
            command, cwd=release, env=env, capture_output=True, encoding="utf-8"
        )
        report = result.stdout + result.stderr
        count = len(re.findall(r"^\s*PASSED\s*•", report, re.M))
        if (
            result.returncode
            or count != expected
            or re.search(r"^\s*(FAILED|ERROR|SKIPPED)\s*•", report, re.M)
        ):
            raise RuntimeError(report)
        print(f"{file} {pattern}: {count} aprobadas", flush=True)

    with TemporaryDirectory(prefix="orionis-ambiguas-") as temporary:
        subprocess.run(
            [sys.executable, "-X", "utf8", "-B", __file__, "--probe"],
            env=env,
            cwd=temporary,
            check=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, nargs="?")
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    if args.probe:
        asyncio.run(probes())
        print("Pasaron las sondas de ámbito, catálogo, idioma y metadatos MCP.")
    elif args.repo:
        main(args.repo.resolve())
    else:
        parser.error("Indica el repositorio Git del núcleo.")
