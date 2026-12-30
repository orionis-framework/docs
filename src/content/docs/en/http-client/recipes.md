---
title: "API integration recipes"
description: "Paginate with cursors, reuse a cached representation, transfer small files and handle rate limits when an integration writes remotely."
editUrl: true
lastUpdated: false
---

Add the relevant function to a service in your existing application and call it from its async controller, command or job with the injected `IHttpManager`. Reuse the [catalog profile](/en/http-client/configuration); add configuration only when the destination is new. These independent recipes do not create an application, server or event loop. Paths, payloads and accepted status codes belong to the example provider: verify them against your integration before making live calls.

## Read all pages of a catalog

Suppose `GET /products` returns `{"items":[{"id":42}],"next_cursor":"next-2"}` and the last page returns `null` for `next_cursor`. Pass the cursor through `params` so the client encodes it. This service validates the document, integer identifiers and cursor before using them; it rejects repeated cursors and stops after at most `max_pages` requests. This bounds page count, not total duration or result size: choose a page limit appropriate to your controller or job, and apply any overall business deadline at that caller.

```python
# Keep callable annotations available to the application container.
from orionis.http.client import IHttpManager


async def product_ids(http: IHttpManager, max_pages: int = 20) -> list[int]:
    """Collect product identifiers from a bounded cursor traversal.

    Parameters
    ----------
    http : IHttpManager
        Application-managed outbound HTTP client.
    max_pages : int, optional
        Maximum number of catalog pages to request.

    Returns
    -------
    list[int]
        Product identifiers in the order supplied by the provider.

    Raises
    ------
    ValueError
        If a page, cursor or traversal limit violates the provider contract.
    """
    catalog = http.client("catalog").acceptJson()
    ids: list[int] = []
    params: dict[str, str] = {}
    seen: set[str] = set()
    for _ in range(max_pages):
        result = await catalog.get("/products", params=params)
        result.throw()
        if not result.ok():
            message = "Expected a page with status 200"
            raise ValueError(message)
        document = result.json()
        if (
            not isinstance(document, dict)
            or not isinstance(document.get("items"), list)
            or "next_cursor" not in document
        ):
            message = "Invalid catalog page"
            raise ValueError(message)
        for item in document["items"]:
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("id"), int)
                or isinstance(item["id"], bool)
            ):
                message = "Invalid catalog product identifier"
                # Invalid provider data violates the remote contract.
                raise ValueError(message)  # noqa: TRY004
            ids.append(item["id"])
        cursor = document["next_cursor"]
        if cursor is None:
            return ids
        if not isinstance(cursor, str) or not cursor or cursor in seen:
            message = "Invalid or repeated catalog cursor"
            raise ValueError(message)
        seen.add(cursor)
        params = {"cursor": cursor}
    message = "Catalog page limit reached"
    raise ValueError(message)
```

For a two-page test, register `GET https://catalog.example.com/products` and `GET https://catalog.example.com/products?cursor=next-2` as separate fixtures. If the second page contains product `43` and `next_cursor` is `null`, the function returns `[42, 43]`. [Testing exact URLs](/en/http-client/testing)

## Reuse a response when the provider returns 304

If the provider supports `ETag`, keep the representation and its tag together. On the first call pass `b""` and `None`. On later calls send the previous tag exactly as received, including quotes. A `304` asks you to keep the saved bytes. It has no replacement document to decode.

```python
from http import HTTPStatus

# Keep callable annotations available to the application container.
from orionis.http.client import IHttpManager


async def refresh_product(
    http: IHttpManager, saved: bytes, etag: str | None,
) -> tuple[bytes, str | None]:
    """Reuse a saved product representation after a conditional request.

    Parameters
    ----------
    http : IHttpManager
        Application-managed outbound HTTP client.
    saved : bytes
        Previously cached representation for the same product and identity.
    etag : str | None
        Entity tag stored with the cached bytes, or None for an initial request.

    Returns
    -------
    tuple[bytes, str | None]
        Representation bytes and their associated entity tag.
    """
    catalog = http.client("catalog")
    if etag is not None:
        catalog = catalog.withHeaders({"If-None-Match": etag})
    result = await catalog.get("/products/42")
    if result.status() == HTTPStatus.NOT_MODIFIED and etag is not None:
        return saved, etag
    result.throw()
    if not result.ok():
        message = "Expected a full product representation"
        raise ValueError(message)
    return result.body(), result.header("ETag")
```

Your application owns this cache. Keep entries separate by product and by any credentials or representation headers that change the result. A different product or account starts with a fresh entry.

## Upload a small file as the request body

Suppose the provider accepts a PDF directly at `PUT /products/42/label`. Read at most one byte beyond the application’s 128 KiB limit before sending. The framework also applies the profile’s request budget. Put blocking file reads in a thread so other tasks on the loop can run.

```python
import asyncio
from http import HTTPStatus
from pathlib import Path

# Keep callable annotations available to the application container.
from orionis.http.client import IHttpManager

LABEL_LIMIT = 128 * 1024
UPLOAD_STATUSES = (HTTPStatus.OK, HTTPStatus.CREATED, HTTPStatus.NO_CONTENT)


def read_label(path: Path) -> bytes:
    """Read a bounded label file before submitting an upload.

    Parameters
    ----------
    path : Path
        Application-controlled path to the PDF label.

    Returns
    -------
    bytes
        File contents within the local 128 KiB limit.

    Raises
    ------
    ValueError
        If the label exceeds the application limit.
    """
    with Path(path).open("rb") as stream:
        body = stream.read(LABEL_LIMIT + 1)
    if len(body) > LABEL_LIMIT:
        message = "Label exceeds 128 KiB"
        raise ValueError(message)
    return body


async def upload_label(http: IHttpManager, path: Path) -> int:
    """Upload a bounded PDF through the configured catalog profile.

    Parameters
    ----------
    http : IHttpManager
        Application-managed outbound HTTP client.
    path : Path
        Application-controlled path to the PDF label.

    Returns
    -------
    int
        Successful status accepted by this provider's upload contract.
    """
    body = await asyncio.to_thread(read_label, path)
    catalog = http.client("catalog").withHeaders({"Content-Type": "application/pdf"})
    result = await catalog.put("/products/42/label", content=body)
    result.throw()
    if result.status() not in UPLOAD_STATUSES:
        message = "Unexpected upload status"
        raise ValueError(message)
    return result.status()
```

To cap the label at 256 KiB in an async operation, use `result = await Http.client("catalog").maxResponseBytes(262144).get("/products/42/label")` with `Http` from `orionis.support.facades`. A lower profile limit still wins. Check the expected `200` and media type before saving `result.body()`. Orionis buffers the body. Use `content=` if the provider accepts a raw file upload. The public API lacks a multipart `files=` argument and a streaming download iterator. [Body formats](/en/http-client/request-data)

Set short timeouts for one catalog lookup and limit the payload to one MiB.

```python
from orionis.support.facades import Http

async def lookup():
    client = Http.client("catalog").connectTimeout(2).timeout(5)
    return await client.deadline(8).maxResponseBytes(1_048_576).get("/products/42")
```

## Handle rate limits and uncertain writes

Suppose `POST /exports` creates one export and returns `201` with `{"id":"exp-7"}`. This provider documents an `Idempotency-Key` header. Create and persist an operation key when the business action begins. Give the same key and payload to every delivery of that action. The provider must actually implement deduplication for this to work.

```python
from http import HTTPStatus

# Keep callable annotations available to the application container.
from orionis.http.client import IHttpManager


class CatalogRateLimit(Exception):
    """Report the provider's rate limit without retrying a remote write."""

    def __init__(self, retry_after: str | None) -> None:
        """Retain the provider's optional retry scheduling hint.

        Parameters
        ----------
        retry_after : str | None
            Retry-After header supplied by the provider, when present.

        Returns
        -------
        None
            Store the hint without interpreting or sleeping on it.
        """
        super().__init__("Catalog rate limit reached")
        self.retry_after = retry_after


async def create_export(http: IHttpManager, operation_key: str) -> str:
    """Create one export using the business operation's persisted key.

    Parameters
    ----------
    http : IHttpManager
        Application-managed outbound HTTP client.
    operation_key : str
        Stable key already persisted for this specific business action.

    Returns
    -------
    str
        Export identifier returned by the provider.

    Raises
    ------
    CatalogRateLimit
        If the provider responds with 429.
    ValueError
        If a non-error response violates the export contract.
    """
    catalog = http.client("catalog").withHeaders({"Idempotency-Key": operation_key})
    result = await catalog.post("/exports", json={"product_id": 42})
    if result.status() == HTTPStatus.TOO_MANY_REQUESTS:
        raise CatalogRateLimit(result.header("Retry-After"))
    result.throw()
    if result.status() != HTTPStatus.CREATED:
        message = "Expected export creation"
        raise ValueError(message)
    export_id = result.json("id", default=None)
    if not isinstance(export_id, str):
        message = "Expected an export ID"
        # Invalid provider data violates the remote contract.
        raise ValueError(message)  # noqa: TRY004
    return export_id
```

The existing controller, service or job can call `await create_export(http, operation_key)` with the stable key already persisted by that business workflow. Its caller can catch `CatalogRateLimit` and reschedule the job. `Retry-After` may contain seconds, an HTTP date or no value. Interpret it according to the provider’s contract and apply a bounded retry policy. Each Orionis send makes one attempt. A timeout after sending a write leaves its remote outcome unknown. Look up the operation by key or reconcile its state before submitting another write. [Timeout phases](/en/http-client/runtime) · [Queue attempts](/en/queues/failures-and-retries)
