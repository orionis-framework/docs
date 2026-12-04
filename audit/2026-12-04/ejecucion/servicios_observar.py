"""Verify representative service outcomes without writing credentials or ciphertext to the inventory."""

import json
from email import policy
from email.parser import BytesParser
from pathlib import Path


async def verify(block, label, value, inputs):
    if hasattr(value, "getStatusCode") and type(value).__name__ == "JSONResponse":
        body = json.loads(value.getBody())
        if label == "unavailable":
            assert value.getStatusCode() == 503
        if label == "handle_failure":
            assert value.getStatusCode() == 409
        if label == "CacheExampleController.__call__":
            assert body == {"products": 42}
        if label == "EncryptionController.decrypt":
            assert body == {"value": "example"} and value.getStatusCode() == 200
        if label == "EncryptionController.encrypt":
            assert body["token"] and body["token"] != inputs["payload"].value
        if label == "DocumentController.store":
            assert value.getStatusCode() == 201 and body["bytes"] == 6
        if label == "AccountController.store":
            assert (
                value.getStatusCode() == 201
                and body["id"]
                and body["email"] == inputs["payload"].email
            )
        if label == "CatalogController.show":
            assert value.getStatusCode() == 200 and body["name"] == "Notebook"
        if "restored" in body:
            assert body["restored"] == "private note"
        if "matches" in body:
            assert body["matches"] is True
        return (
            "JSON decodificado (" + ", ".join(body) + ")"
            if isinstance(body, dict)
            else "JSON decodificado"
        )
    if hasattr(value, "file_path") and value.file_path:
        file = Path(value.file_path)
        message = BytesParser(policy=policy.default).parsebytes(file.read_bytes())
        assert message["To"] and message["From"] and message["Message-ID"]
        return "archivo MIME leído, con emisor, destinatario y Message-ID"
    if label == "ProcessRecordJob.handle":
        from orionis.support.facades import Storage

        raw = await Storage.disk("local").file("records/42.txt").read()
        assert b"42" in raw
        return "archivo records/42.txt leído tras handle()"
    if label == "count_notes":
        assert value == 1
        return "una fila SQLite"
    if label == "PriceCache.quote":
        assert value["total"] == round(inputs["amount"] * inputs["unit_price"], 2)
        return "total comprobado"
    if label == "recover_note":
        assert value == inputs["note"]
        return "texto original recuperado"
    if label == "product_ids":
        assert value == [42]
        return "una página, ID 42"
    if label == "download_label":
        assert value.startswith(b"%PDF-")
        return "firma PDF comprobada"
    if label == "ReportLinks.privateLink":
        from urllib.parse import parse_qs, urlsplit

        url = urlsplit(value)
        query = parse_qs(url.query)
        assert url.hostname == "127.0.0.1" and url.path.endswith("/reports/private.pdf")
        assert query.get("X-Amz-Signature") or query.get("Signature")
        if "X-Amz-Expires" in query:
            assert query["X-Amz-Expires"] == ["300"]
        else:
            import time

            assert 295 <= int(query["Expires"][0]) - time.time() <= 305
        return (
            "URL S3 firmada por el SDK sobre endpoint local; sin petición de descarga"
        )
    if label == "unavailable":
        assert value.getStatusCode() == 503
        return "HTTP 503"
    return ""
