"""Interpretación y circulación de los cuerpos JSON por el componente que los consume."""

import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from comun_otros import AUDIT, page_blocks
from comun import page_blocks as python_blocks
from web_proyecto import slug

STATE = {}


def load_literal(b, ordinal):
    ns = {}
    pb = python_blocks(b.page)[ordinal - 1]
    exec(compile(pb.code, pb.page, "exec"), ns)
    return ns


def translations(b, doc):
    from orionis.localization.loader import TranslationLoader
    from orionis.localization.repository import TranslationRepository
    from orionis.localization.translator import Translator

    page = slug(b)
    if page == "localization/translating-content" and b.ordinal == 3:
        sets = page_blocks(b.page)[:2]
    else:
        sets = [b]
    with TemporaryDirectory() as tmp:
        targets = []
        for block in sets:
            prefix = block.before.rsplit("\x60\x60\x60", 1)[-1]
            paths = re.findall(r"resources/lang/([\w/-]+\.json)", prefix)
            if not paths:
                paths = re.findall(r"\x60((?:en|es)(?:/[\w-]+)?\.json)\x60", prefix)
            fallback = {
                ("views/globals", 16): "en/messages.json",
                ("localization/messages-and-locales", 6): "es.json",
            }
            path = paths[-1] if paths else fallback.get((page, block.ordinal))
            assert path, (block.ordinal, prefix[-140:])
            targets.append(path)
            file = Path(tmp, path)
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(block.code, encoding="utf-8")
        locale = targets[-1].split("/")[0].split(".")[0]
        loader = TranslationLoader(Path(tmp))
        tr = Translator(
            locale=locale,
            fallback="en",
            loader=loader,
            repository=TranslationRepository(loader),
        )
        if page == "localization/translating-content" and b.ordinal == 3:
            expected = {
                "text": tr.get("messages.only_in_english", locale="es"),
                "available": tr.has("messages.only_in_english", locale="es"),
                "translated_here": tr.has(
                    "messages.only_in_english", locale="es", fallback=False
                ),
                "missing": tr.get("messages.unknown", locale="es"),
                "missing_exists": tr.has("messages.unknown", locale="es"),
            }
            assert expected == doc, (expected, doc)
            return b.result(
                "ejecutado",
                "El traductor produjo exactamente los cinco valores JSON con locale es, fallback en y una clave ausente.",
            )
        checked = []

        def walk(mapping, key=""):
            for name, value in mapping.items():
                path = key + name
                if isinstance(value, dict):
                    walk(value, path + ".")
                    continue
                assert tr.has(path, locale=locale, fallback=False)
                assert tr.get(path, locale=locale) == value, (path, value)
                if "|" in value and ":count" in value:
                    assert ":count" not in tr.choice(path, 3, locale=locale)
                checked.append(path)

        prefix = (Path(targets[-1]).stem + ".") if "/" in targets[-1] else ""
        walk(doc, prefix)
        return b.result(
            "ejecutado",
            f"TranslationLoader leyó el JSON como {targets[-1]}; Translator recuperó las {len(checked)} claves hoja y sus valores: {', '.join(checked)}.",
        )


async def validation(b, doc, client):
    page = slug(b)
    n = b.ordinal
    if page.endswith("constraints-and-reference"):
        sys.path.insert(0, str(AUDIT / "previos"))
        from datos_validacion import RULE_KEYS

        same = [
            x
            for x in page_blocks(b.page)
            if x.lang == "json" and x.heading == b.heading
        ]
        good = same[0] == b
        path = "/rules/" + b.heading
        result = await client.post(
            path, content=b.code, headers={"Content-Type": "application/json"}
        )
        body = result.json()
        if good:
            assert result.status_code == 200
            if b.heading in {"StrongPassword", "ConfirmPassword"}:
                assert body == {"accepted": True}
            elif b.heading == "TimezoneAware":
                from datetime import datetime

                assert datetime.fromisoformat(body["value"]) == datetime.fromisoformat(
                    doc["value"]
                )
            else:
                assert body == {"value": doc.get("value")}
            detail = (
                "el controlador devolvió el valor indicado"
                if "value" in body
                else "el controlador devolvió accepted=true"
            )
        else:
            expected = RULE_KEYS.get(
                b.heading, re.sub(r"(?<!^)([A-Z])", r"_\1", b.heading).lower()
            )
            assert (
                result.status_code == 422
                and body["errors"]["value"][0]["rule"] == expected
            )
            detail = "se comprobó el error value." + expected
        return b.result(
            "ejecutado", f"POST literal a {path}: {result.status_code}; {detail}."
        )
    if page == "validation" and n == 2:
        from orionis.schemas import Schema
        from orionis.schemas.constraints import GreaterThanOrEqual, MultipleOf
        from orionis.schemas.fields import Field
        from orionis.schemas.exceptions import ValidationException
        from orionis.schemas.validator import Schema as Validator

        class Quantity(Schema):
            quantity: Field[
                int,
                GreaterThanOrEqual(1, message="Quantity must be positive."),
                MultipleOf(2, message="Quantity must be a multiple of 2."),
            ]

        try:
            await Validator.validate({"quantity": -1}, Quantity)
        except ValidationException as exc:
            assert exc.error() == doc, (exc.error(), doc)
        else:
            raise AssertionError("Se esperaba el rechazo de -1")
        return b.result(
            "ejecutado",
            "El JSON coincide con ValidationException.error() para quantity=-1, con las reglas ge y multiple_of.",
        )
    if page == "validation/application-rules":
        path, payload = (
            ("/batches/preview", {"quantity": 3})
            if n == 3
            else ("/servers/check", {"host": "not a valid hostname"})
        )
    elif page == "validation/validation-and-errors":
        group = page_blocks(b.page)
        path = "/orders/preview" if n < 5 else "/contacts/preview"
        payload = (
            doc if n in (1, 2, 5) else json.loads(group[1 if n in (3, 4) else 4].code)
        )
    elif page == "validation/controllers-and-http" and n == 4:
        path, payload = "/users/preview", {"name": "A", "email": "invalid", "age": 10}
    elif page == "validation/declaring-schemas" and n == 5:
        path, payload = "/typed-values", doc
    else:
        path, payload = "/users/preview", doc
    resp = await client.post(path, json=payload)
    out = resp.json()
    if "errors" in doc:
        assert resp.status_code == 422 and out == doc, (resp.status_code, out, doc)
    elif page == "validation/validation-and-errors" and n == 4:
        actual = out["errors"][doc["field"]][0]
        assert resp.status_code == 422 and all(
            actual[k] == doc[k] for k in ("rule", "message")
        )
    elif page == "validation/validation-and-errors" and n in (2, 5):
        assert resp.status_code == 422 and out == json.loads(
            page_blocks(b.page)[n].code
        )
    elif path == "/typed-values":
        assert resp.status_code == 200 and out == {
            "id": doc["id"],
            "joined_on": doc["joined_on"],
            "total_score": sum(doc["scores"]),
        }
    else:
        assert (
            resp.status_code == 200
            and all(out[k] == doc[k] for k in set(doc) & set(out))
            and bool(set(doc) & set(out))
        ), (out, doc)
    return b.result(
        "ejecutado",
        f"El POST a {path} devolvió {resp.status_code}. Se compararon los valores documentados de {', '.join(doc)}.",
    )


async def mcp_rpc(client, path, doc):
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2026-07-28",
        "MCP-Method": doc["method"],
    }
    if doc["method"] in {"tools/call", "prompts/get", "resources/read"}:
        headers["MCP-Name"] = doc["params"].get("name", doc["params"].get("uri"))
    result = await client.post(path, json=doc, headers=headers)
    assert result.status_code == 200, (result.status_code, result.text[:170])
    if result.headers.get("content-type", "").startswith("text/event-stream"):
        packets = [
            json.loads(x[6:])
            for x in result.text.splitlines()
            if x.startswith("data: ")
        ]
    else:
        packets = [result.json()]
    packet = next(item for item in packets if item.get("id") == doc["id"])
    assert "result" in packet, (path, packet)
    return packet["result"]


async def mcp(b, doc, client):
    n = b.ordinal
    page = slug(b)
    if "jsonrpc" in doc:
        name = (
            {
                1: "progress",
                3: "export",
                4: "export",
                5: "status",
                6: "catalog",
                7: "catalog",
                8: "echo",
            }.get(n)
            if page == "mcp/advanced-workflows"
            else "demo"
        )
        path = "/mcp/" + name
        if n == 5 and page == "mcp/advanced-workflows":
            headers = {
                "Accept": "application/json, text/event-stream",
                "MCP-Protocol-Version": "2026-07-28",
                "MCP-Method": doc["method"],
            }
            async with client.stream("POST", path, json=doc, headers=headers) as resp:
                assert resp.status_code == 200 and "event-stream" in resp.headers.get(
                    "content-type", ""
                )
                async for line in resp.aiter_lines():
                    if line.startswith("data:"):
                        assert json.loads(line[5:]).get("jsonrpc") == "2.0"
                        break
            return b.result(
                "ejecutado",
                "El POST de suscripción abrió un stream SSE 200 y el cliente leyó un primer mensaje JSON-RPC antes de cerrarlo.",
            )
        if n == 4 and name == "export":
            first = await mcp_rpc(client, path, json.loads(page_blocks(b.page)[2].code))
            doc["params"]["requestState"] = first["requestState"]
        result = await mcp_rpc(client, path, doc)
        assert isinstance(result, dict) and result
        assert not result.get("isError", False), (path, result)
        if doc["method"] == "server/discover":
            assert "2026-07-28" in result["supportedVersions"]
        return b.result(
            "ejecutado",
            f"El servidor local respondió a {doc['method']} con el mismo id y los campos {', '.join(result)}.",
        )
    if page == "mcp/responses-and-content":
        from orionis.mcp import McpResponse

        source = McpResponse.structured(doc["structuredContent"])
        assert (
            json.loads(source.content[0].text)
            == json.loads(doc["content"][0]["text"])
            == doc["structuredContent"]
            and not source.is_error
            and doc["resultType"] == "complete"
        )
        return b.result(
            "ejecutado",
            "McpResponse.structured conservó el resultado de la orden, su copia en TextContent y el estado satisfactorio del JSON.",
        )
    if page == "mcp/prompts":
        msg = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "prompts/get",
            "params": {
                **doc,
                "_meta": {
                    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                    "io.modelcontextprotocol/clientCapabilities": {},
                },
            },
        }
        result = await mcp_rpc(client, "/mcp/prompt", msg)
        assert "Ada" in json.dumps(result)
        return b.result(
            "ejecutado",
            "prompts/get recibió el objeto como params y devolvió un mensaje para Ada.",
        )
    entries = doc.get("mcpServers", {"example": doc})
    assert all(
        urlsplit(v["url"]).scheme in {"http", "https"}
        and v["protocol"] == "stateless"
        and v["supports_parallel_tool_calls"] is True
        for v in entries.values()
    )
    return b.result(
        "declaración",
        "Configuración del consumidor MCP: se cotejaron URL absoluta, protocolo stateless y paralelismo en "
        + ", ".join(entries)
        + ".",
    )


async def check(b, client):
    doc = json.loads(b.code)
    page = slug(b)
    if page.startswith("localization") or page == "views/globals":
        return translations(b, doc)
    if page.startswith("mcp/"):
        return await mcp(b, doc, client)
    if page.startswith("validation") and "type" not in doc:
        return await validation(b, doc, client)
    if doc.get("type") in {"invoke", "completion"} if isinstance(doc, dict) else False:
        from orionis.realtime.protocol import HubProtocol
        from orionis.http.websocket_message import WebSocketMessage
        from orionis.http.websocket_message import WebSocketMessageType

        wire = HubProtocol("json")
        msg = wire.decode(WebSocketMessage(type=WebSocketMessageType.TEXT, data=b.code))
        assert msg.id == doc["id"]
        if "target" in doc:
            assert msg.target == doc["target"] and list(msg.args) == doc["args"]
        elif "error" in doc:
            assert msg.error.code == doc["error"]["code"]
        else:
            assert msg.result == doc["result"]
        return b.result(
            "ejecutado",
            f"HubProtocol JSON decodificó el frame {doc['type']}, id {msg.id}, y se cotejó su carga.",
        )
    if page == "http/requests":
        res = await client.post(
            "/payloads/urlencoded",
            content="name=Ada+Lovelace&tag=python&tag=api&empty=",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        assert res.json() == doc
        return b.result(
            "ejecutado",
            "La respuesta del controlador a un formulario con tag repetido y empty vacío coincidió con el JSON completo.",
        )
    if page == "contribute/guide":
        pattern = doc["sonarlint.rules"]["python:S100"]["parameters"]["format"]
        assert re.fullmatch(pattern, "getStatus") and not re.fullmatch(pattern, "123")
        return b.result(
            "declaración",
            "Se comprobó el formato de reglas SonarLint y se aplicó la regex S100 a un nombre válido e inválido.",
        )
    if page == "testing/results-and-reference":
        from orionis.test.entities.result import TestResult
        from dataclasses import fields

        assert all(
            set(entry) == {f.name for f in fields(TestResult)}
            and entry["status"] == "PASSED"
            and entry["execution_time"] >= 0
            for entry in doc
        )
        return b.result(
            "declaración",
            "El registro JSON contiene los campos de TestResult del tag, estado PASSED y duración positiva.",
        )
    if page == "authentication/account-recovery":
        from orionis.http.default.schemas.reset_password import ResetPasswordSchema
        from orionis.schemas.validator import Schema as Validator

        sample = {**doc, "token": Path("recovery-token.txt").read_text("utf8")}
        typed = await Validator.validate(sample, ResetPasswordSchema)
        assert typed.email == doc["email"] and typed.password == doc["password"]
        form = await client.get("/docs/template/views_globals/15")
        session_token = re.search(
            r'<meta name="csrf-token" content="([^"]+)">', form.text
        )
        assert session_token, form.status_code
        headers = {"Accept": "application/json", "X-CSRF-Token": session_token[1]}
        for expected in (200, 400):
            reply = await client.post(
                "/account/password/reset", json=sample, headers=headers
            )
            assert reply.status_code == expected, (expected, reply.status_code)
            assert (
                "message" in reply.json()
                and reply.headers.get("cache-control") == "no-store"
            )
        return b.result(
            "ejecutado",
            "PasswordBroker emitió el token del usuario de prueba. El POST del bloque con CSRF devolvió 200 y consumió ese token. El mismo POST devolvió 400 al repetirlo.",
        )
    if page == "authentication":
        from orionis.auth import AuthenticationContext

        guest = AuthenticationContext(guard="token")
        assert doc == {
            "authenticated": guest.isAuthenticated,
            "guest": guest.isGuest,
            "identifier": guest.identifier(),
            "guard": guest.guard,
        }
        return b.result(
            "ejecutado",
            "El JSON coincide con los cuatro valores de un contexto token sin identidad.",
        )
    raise ValueError((page, b.ordinal))
