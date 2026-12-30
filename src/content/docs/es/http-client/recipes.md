---
title: "Recetas de integración con APIs"
description: "Recorre páginas por cursor, reutiliza una respuesta en caché, transfiere archivos pequeños y gestiona los límites de frecuencia al escribir en un servicio remoto."
editUrl: true
lastUpdated: false
---

Añade la función correspondiente a un servicio de tu aplicación existente y llámala desde su controlador, comando o trabajo asíncrono con `IHttpManager` inyectado. Reutiliza el [perfil del catálogo](/es/http-client/configuration); configura otro destino solo si la integración es nueva. Las recetas son independientes y no crean otra aplicación, servidor ni bucle de eventos. Las rutas, cuerpos y estados esperados pertenecen al proveedor del ejemplo: contrástalos con tu integración antes de acceder a la red.

## Recorrer todas las páginas de un catálogo

Supón que `GET /products` devuelve `{"items":[{"id":42}],"next_cursor":"next-2"}` y que la última página entrega `null` en `next_cursor`. Pasa el cursor mediante `params` para que el cliente lo codifique. Este servicio valida el documento, los identificadores enteros y el cursor antes de utilizarlos; rechaza cursores repetidos y realiza como máximo `max_pages` peticiones. Es un límite por número de páginas, no de duración total ni de tamaño del resultado: elige un valor apropiado para el controlador o trabajo y aplica el plazo global de negocio en ese consumidor cuando sea necesario.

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

Para probar dos páginas, registra por separado `GET https://catalog.example.com/products` y `GET https://catalog.example.com/products?cursor=next-2`. Si la segunda página contiene el producto `43` y su cursor es `null`, la función devuelve `[42, 43]`. [Pruebas con la URL exacta](/es/http-client/testing)

## Reutilizar una respuesta cuando el proveedor devuelve 304

Si el proveedor admite `ETag`, guarda juntos el contenido y su etiqueta. En la primera consulta pasa `b""` y `None`. En las siguientes envía la etiqueta anterior tal como la recibiste, incluidas las comillas. Un `304` indica que puedes seguir usando los bytes guardados. Su cuerpo no contiene un documento nuevo que puedas decodificar.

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

Tu aplicación gestiona esta caché. Separa las entradas por producto y por las credenciales o cabeceras que cambien el contenido. Para otro producto u otra cuenta, comienza con una entrada independiente.

## Subir un archivo pequeño como cuerpo de la petición

Supón que el proveedor acepta el PDF directamente en `PUT /products/42/label`. Antes del envío, la función lee como máximo un byte por encima del límite de 128 KiB decidido por la aplicación. El framework también aplica el límite de petición del perfil. La lectura del archivo se hace en otro hilo para que las demás tareas asíncronas puedan continuar.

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

Para limitar la etiqueta a 256 KiB dentro de una operación asíncrona, usa `result = await Http.client("catalog").maxResponseBytes(262144).get("/products/42/label")` con `Http` de `orionis.support.facades`. Si el perfil fija un límite inferior, prevalece ese valor. Comprueba el `200` y el tipo de medio esperados antes de guardar `result.body()`. Orionis carga el cuerpo en memoria. Usa `content=` si el proveedor acepta el archivo como cuerpo. La API pública carece de un argumento multipart `files=` y de un iterador de descarga en streaming. [Formatos de envío](/es/http-client/request-data)

Define tiempos de espera cortos para una consulta al catálogo y limita la respuesta a un MiB.

```python
from orionis.support.facades import Http

async def lookup():
    client = Http.client("catalog").connectTimeout(2).timeout(5)
    return await client.deadline(8).maxResponseBytes(1_048_576).get("/products/42")
```

## Gestionar un 429 y una escritura con resultado incierto

Supón que `POST /exports` crea una exportación y devuelve `201` con `{"id":"exp-7"}`. Este proveedor reconoce la cabecera `Idempotency-Key`. Al iniciar la acción de negocio, crea y guarda una clave de operación. Utiliza esa misma clave y el mismo cuerpo en cada entrega de la acción. Para evitar duplicados, el proveedor debe ofrecer esa garantía.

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

El controlador, servicio o trabajo existente puede ejecutar `await create_export(http, operation_key)` con la clave estable que ya persiste ese flujo de negocio. Su consumidor puede capturar `CatalogRateLimit` y reprogramar el trabajo. `Retry-After` puede indicar segundos, una fecha HTTP o estar ausente. Interpreta el valor según el contrato del proveedor y limita los reintentos. Cada envío de Orionis realiza un intento. Si vence el plazo tras enviar una escritura, su resultado remoto es incierto. Consulta la operación por clave o comprueba su estado antes de volver a enviarla. [Fases del timeout](/es/http-client/runtime) · [Intentos de la cola](/es/queues/failures-and-retries)
