---
title: "Enviar peticiones"
description: "Elige destino y método HTTP, añade parámetros a la URL, autentica una petición y envía JSON, formularios o bytes."
editUrl: true
lastUpdated: false
---

Los ejemplos utilizan el perfil `catalog` de [Configurar integraciones](/es/http-client/configuration). Un controlador, comando o trabajo puede invocar estas funciones dentro de la aplicación asíncrona de Orionis. Importa `Http` desde `orionis.support.facades.http`. Al llamar a `client()` o a un método como `acceptJson()` se prepara una cadena nueva de forma síncrona. Usa `await` en el método que envía la petición.

## Elegir el destino

| Punto de partida | Ejemplo | Cuándo conviene |
| --- | --- | --- |
| Integración con nombre | `await Http.client("catalog").get("/products/42")` | Reutilizar su origen, sus cabeceras y sus límites. |
| Origen elegido en el código | `await Http.baseUrl("https://catalog.example.com").get("/products/42")` | Usar los valores globales y fijar el origen antes de añadir credenciales. |
| URL absoluta | `await Http.get("https://catalog.example.com/products/42")` | Hacer una llamada puntual a un origen autorizado sin definir un perfil. |

Con un perfil o con `baseUrl()`, indica una ruta que empiece por **una sola barra**, como `/v2/products`. Un cliente vinculado rechaza una URL completa, una ruta como `products` y una referencia a otro servidor que empiece por `//`. Si utilizas el cliente sin vincular, indica la URL HTTPS completa. Esto también afecta a las URL que devuelva una API para paginar o redirigir. Antes de seguirlas, comprueba que el origen corresponda a la integración que querías consultar. Un cliente con nombre conserva su origen al reutilizarse.

## Leer una lista y añadir parámetros a la URL

El catálogo de este ejemplo devuelve `{"data":{"items":[{"name":"Notebook"}]}}` y acepta más de un parámetro `tag`. La función devuelve `["Notebook"]`.

```python
from orionis.support.facades.http import Http


async def product_names() -> list[str]:
    catalog = Http.client("catalog").acceptJson()
    response = await catalog.get(
        "/products?page=2",
        params=[("tag", "books"), ("tag", "music")],
    )
    return [item["name"] for item in response.throw().json("data.items")]
```

La petición final es `GET /products?page=2&tag=books&tag=music`. Para claves únicas basta con `params={"page": "2", "sort": "name"}`. Para repetir claves o mantener un orden específico, usa una lista de pares de cadenas. Orionis añade los parámetros después de los que ya contiene la URL. Proporciona el texto original para que codifique una sola vez los espacios, las tildes y los signos de puntuación. Convierte números y booleanos a las cadenas que espere la API. La URL final admite hasta 8192 bytes. Si necesitas un filtro estructurado más grande, consulta [Buscar con HTTP QUERY](/es/http-client/query).

## Elegir el método que admite la API

Estos ejemplos suponen que ya has seleccionado `catalog = Http.client("catalog")` dentro de una función asíncrona. Usa la ruta y los campos que documente el servicio externo.

| Objetivo | Ejemplo | Cómo usar el resultado |
| --- | --- | --- |
| Leer un producto | `await catalog.get("/products/42")` | Lee la representación con `throw().json()`. |
| Consultar metadatos sin descargar un cuerpo | `await catalog.head("/products/42")` | Consulta `status()` y `header("ETag")`. |
| Descubrir qué admite una ruta | `await catalog.options("/products")` | Busca cabeceras como `Allow` o `Accept-Query` cuando el servicio las devuelva. |
| Buscar con un cuerpo | `await catalog.query("/products", json={"available": True})` | Lee los resultados que devuelve una ruta compatible. |
| Crear un producto | `await catalog.post("/products", json={"name": "Notebook"})` | La API puede devolver `201` y la cabecera `Location`. |
| Reemplazar un producto | `await catalog.put("/products/42", json={"name": "Notebook", "quantity": 5})` | Envía la representación completa que exige el servicio. |
| Actualizar campos concretos | `await catalog.patch("/products/42", json={"quantity": 6})` | Usa el tipo de contenido y el formato de actualización que acepte la API. |
| Eliminar un producto | `await catalog.delete("/products/42")` | Si devuelve `204`, consulta el estado. La respuesta no contiene cuerpo. |

Si el código elige entre varios métodos en tiempo de ejecución, `await catalog.send("HEAD", "/products/42")` aplica la misma política y devuelve el mismo tipo de respuesta. `send()` admite los ocho métodos de la tabla. `GET` y `HEAD` rechazan cuerpos explícitos. En los demás métodos, cada servicio determina qué datos acepta. Cada envío realiza un intento. [Leer respuestas y gestionar errores](/es/http-client/responses)

## Elegir cómo codificar el cuerpo

Las opciones por llamada son `params=`, `headers=` y uno de los argumentos `json=`, `data=` o `content=`. Puedes omitir el cuerpo cuando el método lo permita. Elige el formato que indique la documentación de la integración.

```python
from orionis.support.facades.http import Http


async def create_product():
    response = await Http.client("catalog").post(
        "/products", json={"name": "Notebook", "quantity": 2}
    )
    return response.throw().json()


async def update_labels():
    response = await Http.client("catalog").asForm().patch(
        "/products/42", data=[("label", "new"), ("label", "paper")]
    )
    return response.throw().status()


async def replace_document(document: bytes):
    response = await Http.client("catalog").put(
        "/products/42",
        content=document,
        headers={"Content-Type": "application/octet-stream"},
    )
    return response.throw().status()
```

- **JSON.** Acepta diccionarios con claves de texto, listas, cadenas, números finitos, booleanos y `None`. Por ejemplo, `json=None` envía los bytes de `null`. Al omitir `json` la petición queda sin ese cuerpo. Convierte fechas, decimales y objetos propios al formato que espere el servicio. Orionis codifica el JSON en UTF-8 y asigna `application/json` por defecto. Puedes indicar un tipo concreto compatible con `application/*+json`, como `application/merge-patch+json`.
- **Formulario.** `data=` selecciona automáticamente `application/x-www-form-urlencoded`. `asForm()` permite fijar ese formato en una cadena reutilizable. El formulario acepta un diccionario de cadenas o una secuencia de pares de cadenas. El ejemplo envía `label=new&label=paper`. Los codificadores JSON y de formulario rechazan una cabecera `Content-Type` incompatible o una codificación de caracteres explícita distinta de UTF-8.
- **Bytes.** Pasa un valor `bytes` en `content=` e indica el `Content-Type` que corresponda al contenido. Para texto plano en UTF-8, por ejemplo, usa `content=message.encode("utf-8")` con `text/plain; charset=utf-8`. La v1 recibe los bytes completos y aplica un límite de tamaño. La interfaz no incluye objetos de archivo, iteradores de streaming ni un argumento `files=` para multipart.

El límite de bytes se aplica al cuerpo ya codificado. Para documentos JSON grandes o profundos hay además límites fijos de 64 niveles de anidamiento y 65 536 valores visitados. Lee la respuesta según el contenido recibido. Para una respuesta `204` vacía basta con consultar el estado.

## Autenticar y añadir cabeceras

Selecciona el destino antes de añadir credenciales. En este ejemplo el llamador obtiene el token en tiempo de ejecución y el identificador de seguimiento viaja únicamente en el GET.

```python
from orionis.support.facades.http import Http


async def private_product(token: str, request_id: str):
    catalog = Http.client("catalog").acceptJson()
    private = catalog.withToken(token)
    result = await private.get("/products/42", headers={"X-Request-ID": request_id})
    return result.throw().json()
```

Para autenticación básica, sustituye `catalog.withToken(token)` por `catalog.withBasicAuth(username, password)`. Un token Bearer debe ser ASCII imprimible sin espacios. Las credenciales de autenticación básica admiten texto imprimible, incluido Unicode. El nombre de usuario no puede contener dos puntos. Si el servicio requiere su propia cabecera para una clave de API, usa `catalog.withHeaders({"X-API-Key": api_key})` en el cliente vinculado. Mantén los tokens y las claves fuera de la URL y de la configuración compilada.

Las cabeceras del perfil se aplican por defecto. `withHeaders({...})` y `acceptJson()` devuelven cadenas nuevas. `headers={...}` en el envío reemplaza cualquier cabecera del mismo nombre solo para esa petición, sin distinguir mayúsculas. La cadena `catalog` puede volver a utilizarse sin el token de `private`. Antes de vincular un origen, `withHeaders()` solo admite `Accept` y `Content-Type`. Los nombres deben ser válidos para HTTP y los valores deben ser cadenas ASCII imprimibles sin espacios en los extremos. El límite para todas las cabeceras combinadas es de 16 KiB, incluidas las que genera el cliente para el servidor y la longitud del cuerpo.

Orionis reserva las cabeceras `Authorization`, `Cookie`, `Cookie2`, `Host`, `Content-Length`, `Transfer-Encoding`, `Connection`, `Keep-Alive`, `Proxy-Authorization`, `Proxy-Authenticate`, `Proxy-Connection`, `TE`, `Trailer`, `Upgrade`, `Accept-Encoding`, `Expect`. Usa los métodos de autenticación para `Authorization`. Puedes leer las cabeceras `Set-Cookie` que recibas. Cada petición usa las credenciales que elijas expresamente para ella.
