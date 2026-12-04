"""Check that the built site displays the consumer-facing corrections from this pass."""

from html.parser import HTMLParser
from pathlib import Path


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.chunks = []

    def handle_data(self, data):
        self.chunks.append(data)


ROOT = Path(__file__).resolve().parents[3]
BILINGUAL = {
    "database/query-filters": [
        "whereColumn(first: str, operator: str, second: str)",
        "orWhereColumn(first: str, operator: str, second: str)",
    ],
    "mail/composing-mail": ["orionis.mail.entities.address", "orionis.mail.types"],
    "queues/failures-and-retries": ["failed_id", "failure_id", "IFailedJobRepository"],
    "mcp/responses-and-content": ['sizes=("32x32",), theme="dark"'],
    "mcp/http-and-clients": ["MCP_PROTOCOL_VERSION"],
    "http/requests": [
        "orionis.http.contracts.request.IRequest",
        "MediaTypeRegistry | None",
        "IMediaTypeRegistry",
    ],
    "http/responses": ["orionis.http.contracts.response.IResponse"],
    "http-client/request-data": ["Http.send(method, url)", "Http.query(url, json="],
}


if __name__ == "__main__":
    pages = {
        (locale, slug): terms
        for locale in ("en", "es")
        for slug, terms in BILINGUAL.items()
    }
    pages["es", "utilities/extensions/runtime-utilities"] = [
        "repr(MISSING)",
        "<MISSING>",
    ]
    for (locale, slug), terms in pages.items():
        file = ROOT / "dist" / locale / slug / "index.html"
        html = Text()
        html.feed(file.read_text("utf-8"))
        visible = " ".join("".join(html.chunks).split())
        for term in terms:
            if term not in visible:
                raise ValueError(f"{locale}/{slug}: falta {term!r} en el HTML")
    print(f"{len(pages)} páginas HTML contienen los cambios comprobados")
