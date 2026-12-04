"""Contrastar las representaciones de ida y vuelta del capítulo HTTP."""

from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree.ElementTree import fromstring


def verify(page, n, path, args, status, header, body):
    if page == "http/requests":
        data = json.loads(body)
        if n in (1, 2):
            assert data == json.loads(args[args.index("--data-raw") + 1])
        if n in (3, 13):
            assert data == {"value": json.loads(args[args.index("--data-raw") + 1])}
        if n == 6:
            assert data["title"] == "Documents" and data["labels"] == [
                "profile",
                "archive",
            ]
            assert [(f["filename"], f["size"]) for f in data["files"]] == [
                (f, Path(f).stat().st_size) for f in ("avatar.png", "notes.txt")
            ]
        if n == 7:
            assert (
                status == 201
                and data["original_name"] == "notes.txt"
                and data["size"] == Path("notes.txt").stat().st_size
            )
            assert re.fullmatch("[a-f0-9]{32}", data["id"])
        if n == 8:
            assert data == {"root": "user", "name": "Ada", "items": ["python", "api"]}
        if n == 9:
            literal = args[args.index("--data-raw") + 1]
            assert data == {"text": literal, "characters": len(literal)}
        if n in (10, 11):
            content = Path("notes.txt").read_bytes()
            assert data == {"size": len(content), "sha256": sha256(content).hexdigest()}
        if n == 12:
            assert (
                str(data["item_id"]) == "42"
                and data["tags"] == ["python", "api"]
                and data["page"] == "2"
            )
            assert (
                data["language"] == "en"
                and data["client_header"] == "documentation"
                and data["bearer_present"]
            )
    if page == "http/responses":
        product = {"id": 7, "name": "Notebook"}
        if n == 1:
            assert (
                status == 201
                and json.loads(body) == product
                and b"location: /products/7" in header.lower()
            )
        if n == 2:
            assert json.loads(body) == [product, {"id": 8, "name": "Pen"}]
        if n == 3:
            assert json.loads(body) == product and status == (
                201 if path.endswith("schema-product") else 200
            )
        if n == 4:
            assert (
                body
                == {
                    "/responses/text": b"Ready",
                    "/responses/html": b"<h1>Ready</h1>",
                    "/responses/example": b"",
                }[path]
            )
        if n == 5:
            if path.endswith("/xml"):
                assert fromstring(body).findtext("id") == "7"
            if path.endswith("/binary"):
                assert body == bytes([0, 1, 2])
            if path.endswith("/msgpack"):
                import msgspec

                assert msgspec.msgpack.decode(body) == product
        if n == 10:
            assert body == b"id,name\n7,Notebook\n"
    if page == "realtime/streaming-and-sse" and n == 2:
        ids = re.findall(rb"^id:\s*(\d+)", body, re.M)
        if "Last-Event-ID: 2" in args:
            assert ids and all(int(i) > 2 for i in ids)
        else:
            assert ids and ids[0] == b"1"
