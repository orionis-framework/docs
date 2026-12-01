---
title: "Recetas de integración con APIs"
description: "Recorre páginas por cursor, reutiliza una respuesta en caché, transfiere archivos pequeños y gestiona los límites de frecuencia al escribir en un servicio remoto."
editUrl: true
lastUpdated: false
---

Cada receta parte del [perfil del catálogo](/es/http-client/configuration). Las rutas, los campos de respuesta y los estados esperados pertenecen al proveedor del ejemplo. Contrasta esos datos con la API que vayas a integrar.

## Recorrer todas las páginas de un catálogo

Supón que `GET /products` devuelve `{"items":[{"id":42}],"next_cursor":"next-2"}` y que la última página entrega `null` en `next_cursor`. Pasa el cursor mediante `params` para que el cliente lo codifique. Mantén la ruta vinculada al catálogo y detén el recorrido si se repite un cursor o se supera el número máximo de páginas.

```python
from orionis.http.client.contracts import IHttpManager


async def product_ids(http: IHttpManager, max_pages: int = 20) -> list[int]:
    catalog = http.client("catalog").acceptJson()
    ids = []
    params = {}
    seen = set()
    for _ in range(max_pages):
        result = await catalog.get("/products", params=params)
        result.throw()
        if not result.ok():
            raise ValueError("Expected a page with status 200")
        data = result.json()
        ids.extend(item["id"] for item in data["items"])
        cursor = data["next_cursor"]
        if cursor is None:
            return ids
        if not isinstance(cursor, str) or not cursor or cursor in seen:
            raise ValueError("Invalid or repeated catalog cursor")
        seen.add(cursor)
        params = {"cursor": cursor}
    raise ValueError("Catalog page limit reached")
```

Para probar dos páginas, registra por separado `GET https://catalog.example.com/products` y `GET https://catalog.example.com/products?cursor=next-2`. Si la segunda página contiene el producto `43` y su cursor es `null`, la función devuelve `[42, 43]`. [Pruebas con la URL exacta](/es/http-client/testing)

## Reutilizar una respuesta cuando el proveedor devuelve 304

Si el proveedor admite `ETag`, guarda juntos el contenido y su etiqueta. En la primera consulta pasa `b""` y `None`. En las siguientes envía la etiqueta anterior tal como la recibiste, incluidas las comillas. Un `304` indica que puedes seguir usando los bytes guardados. Su cuerpo no contiene un documento nuevo que puedas decodificar.

```python
from orionis.http.client.contracts import IHttpManager


async def refresh_product(
    http: IHttpManager, saved: bytes, etag: str | None
) -> tuple[bytes, str | None]:
    catalog = http.client("catalog")
    if etag is not None:
        catalog = catalog.withHeaders({"If-None-Match": etag})
    result = await catalog.get("/products/42")
    if result.status() == 304 and etag is not None:
        return saved, etag
    result.throw()
    if not result.ok():
        raise ValueError("Expected a full product representation")
    return result.body(), result.header("ETag")
```

Tu aplicación gestiona esta caché. Separa las entradas por producto y por las credenciales o cabeceras que cambien el contenido. Para otro producto u otra cuenta, comienza con una entrada independiente.

## Subir un archivo pequeño como cuerpo de la petición

Supón que el proveedor acepta el PDF directamente en `PUT /products/42/label`. Antes del envío, la función lee como máximo un byte por encima del límite de 128 KiB decidido por la aplicación. El framework también aplica el límite de petición del perfil. La lectura del archivo se hace en otro hilo para que las demás tareas asíncronas puedan continuar.

```python
import asyncio
from pathlib import Path

from orionis.http.client.contracts import IHttpManager


def read_label(path: Path) -> bytes:
    limit = 128 * 1024
    with path.open("rb") as stream:
        body = stream.read(limit + 1)
    if len(body) > limit:
        raise ValueError("Label exceeds 128 KiB")
    return body


async def upload_label(http: IHttpManager, path: Path) -> int:
    body = await asyncio.to_thread(read_label, path)
    catalog = http.client("catalog").withHeaders({"Content-Type": "application/pdf"})
    result = await catalog.put("/products/42/label", content=body)
    result.throw()
    if result.status() not in (200, 201, 204):
        raise ValueError("Unexpected upload status")
    return result.status()
```

Para descargar un archivo pequeño, usa `await http.client("catalog").get("/products/42/label")`, comprueba que recibiste el `200` y el tipo de medio esperados, y guarda `result.body()`. El contenido debe caber en `max_response_bytes`. La API pública de la versión 1.10.0 carga el cuerpo en memoria y carece del argumento multipart `files=` y de un iterador de descarga en streaming. Usa `content=` si el proveedor acepta el archivo como cuerpo. [Formatos de envío](/es/http-client/request-data)

## Gestionar un 429 y una escritura con resultado incierto

Supón que `POST /exports` crea una exportación y devuelve `201` con `{"id":"exp-7"}`. Este proveedor reconoce la cabecera `Idempotency-Key`. Al iniciar la acción de negocio, crea y guarda una clave de operación. Utiliza esa misma clave y el mismo cuerpo en cada entrega de la acción. Para evitar duplicados, el proveedor debe ofrecer esa garantía.

```python
from orionis.http.client.contracts import IHttpManager


class CatalogRateLimit(Exception):
    def __init__(self, retry_after: str | None) -> None:
        super().__init__("Catalog rate limit reached")
        self.retry_after = retry_after


async def create_export(http: IHttpManager, operation_key: str) -> str:
    catalog = http.client("catalog").withHeaders({"Idempotency-Key": operation_key})
    result = await catalog.post("/exports", json={"product_id": 42})
    if result.status() == 429:
        raise CatalogRateLimit(result.header("Retry-After"))
    result.throw()
    if result.status() != 201:
        raise ValueError("Expected export creation")
    export_id = result.json("id", default=None)
    if not isinstance(export_id, str):
        raise ValueError("Expected an export ID")
    return export_id
```

El consumidor puede capturar `CatalogRateLimit` y reprogramar el trabajo. `Retry-After` puede indicar segundos, una fecha HTTP o estar ausente. Interpreta el valor según el contrato del proveedor y limita los reintentos. Cada envío de Orionis realiza un intento. Si vence el plazo tras enviar una escritura, su resultado remoto es incierto. Consulta la operación por clave o comprueba su estado antes de volver a enviarla. [Fases del timeout](/es/http-client/runtime) · [Intentos de la cola](/es/queues/failures-and-retries)
