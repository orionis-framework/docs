---
title: "Parámetros, cuerpos y autenticación"
description: "Construye una petición HTTP con parámetros, JSON, formularios o bytes. Selecciona el origen, añade cabeceras y credenciales y ajusta sus plazos."
editUrl: true
lastUpdated: false
---

Los ejemplos parten del perfil `catalog` de la [primera petición](/es/http-client). Ese perfil autoriza `https://catalog.example.com`. Para probarlos con tu proveedor, cambia el origen en la configuración y usa las rutas que admita su API. Añade esta importación al archivo que contenga el ejemplo. Ejecuta sus funciones desde un controlador, un comando u otro punto asíncrono con la aplicación iniciada.

```python
from orionis.support.facades import Http
```

## Elegir el destino

### Usar una URL absoluta

```python
async def product_by_url():
    result = await Http.get("https://catalog.example.com/products/42")
    return result.throw().json()
```

Para una llamada puntual, pasa la URL HTTPS completa. Orionis comprueba que el origen figure en `allowed_origins` y usa los límites globales. Puedes usar ese destino con `Http.get(url)`, `Http.head(url)`, `Http.options(url)`, `Http.query(url, json=filtros)`, `Http.post(url)`, `Http.put(url)`, `Http.patch(url)` y `Http.delete(url)`. Usa `Http.send(method, url)` cuando elijas el verbo en tiempo de ejecución. `QUERY` requiere un cuerpo explícito. Espera el resultado de cada llamada con `await`.

### Fijar un origen para varias llamadas

```python
async def product_on_origin():
    catalog = Http.baseUrl("https://catalog.example.com")
    result = await catalog.get("/products/42")
    return result.throw().json()
```

`baseUrl()` recibe el origen HTTPS y, si corresponde, el puerto. Indica el prefijo de API en la ruta, por ejemplo `/v2/products/42`. Puedes reutilizar `catalog` para otros recursos de ese origen.

### Seleccionar la integración por nombre

```python
async def product_by_profile():
    catalog = Http.client("catalog")
    result = await catalog.get("/products/42")
    return result.throw().json()
```

`client("catalog")` recupera el origen, las cabeceras y los límites de su [perfil](/es/http-client/configuration). Con un perfil o un origen fijado, cada ruta empieza por una sola barra. Orionis rechaza `products/42`, `//otro-servidor/productos` y una URL absoluta en esa cadena.

## Añadir parámetros a la URL

```python
async def list_products():
    result = await Http.client("catalog").get(
        "/products", params={"page": "2", "sort": "name"}
    )
    return result.throw().json("data")
```

Esto envía `GET /products?page=2&sort=name`. `params` acepta un diccionario de cadenas para claves únicas. Convierte números, fechas y booleanos al texto que indique tu proveedor.

```python
async def filter_products():
    result = await Http.client("catalog").get(
        "/products?page=2", params=[("tag", "home office"), ("tag", "café")]
    )
    return result.throw().json("data")
```

Se envía `GET /products?page=2&tag=home+office&tag=caf%C3%A9`. Los pares conservan su orden, pueden repetir la clave y se añaden a los parámetros presentes en la URL. Pasa el texto original para que Orionis lo codifique una sola vez. La URL final admite 8192 bytes. Puedes combinar `params=` con un cuerpo cuando el método lo permita. [Elegir el método](/es/http-client/requests)

## Enviar JSON

```python
async def create_product():
    catalog = Http.client("catalog").acceptJson()
    result = await catalog.post(
        "/products", json={"sku": "NB-42", "name": "Notebook", "stock": 8}
    )
    return result.throw().json("data.id")
```

`json=` serializa el objeto en UTF-8 y añade `Content-Type: application/json`. `acceptJson()` envía `Accept: application/json` para pedir ese formato de **respuesta**. El ejemplo espera que la API devuelva un objeto como `{"data":{"id":42}}`.

```python
async def change_stock():
    result = await Http.client("catalog").patch(
        "/products/42",
        json={"stock": 4},
        headers={"Content-Type": "application/merge-patch+json"},
    )
    return result.throw().status()
```

Si el endpoint exige un tipo JSON específico, puedes enviarlo con `headers=`. Los tipos `application/json` y `application/…+json` son compatibles con el codificador. Un `Content-Type: text/plain` o un charset explícito distinto de UTF-8 con `json=` provoca `HttpRequestException` antes del envío.

Se admiten diccionarios con claves de texto, listas, cadenas, números finitos, booleanos y `None`. Convierte las fechas, los decimales y los modelos de tu aplicación a esos tipos. Además del límite de bytes del perfil, el cliente comprueba la profundidad del JSON (64 niveles) y el número de valores visitados (65 536).

## Omitir el cuerpo, enviar JSON null o enviar cero bytes

```python
async def trigger_refresh():
    result = await Http.client("catalog").post("/refresh")
    return result.throw().status()


async def unset_preference():
    result = await Http.client("catalog").put("/preferences/default", json=None)
    return result.throw().status()


async def clear_note():
    result = await Http.client("catalog").put(
        "/products/42/note", content=b"", headers={"Content-Type": "text/plain"}
    )
    return result.throw().status()
```

La primera función solicita una acción sin proporcionar cuerpo. La segunda envía los cuatro bytes de `null` con tipo JSON. La tercera entrega explícitamente cero bytes como texto plano. Un cuerpo omitido y un cuerpo de cero bytes pueden producir la misma longitud en la red; elige la representación que acepte el proveedor. Usa un solo argumento de cuerpo por envío. `GET` y `HEAD` rechazan cualquier cuerpo explícito. `QUERY` requiere un cuerpo explícito y un tipo de medio concreto.

## Enviar un formulario

```python
async def submit_form():
    result = await Http.client("catalog").post(
        "/subscriptions", data={"email": "reader@example.com", "list": "stock alerts"}
    )
    return result.throw().status()
```

`data=` codifica el formulario como `application/x-www-form-urlencoded`. Aquí el cuerpo es `email=reader%40example.com&list=stock+alerts`. Los valores y las claves del diccionario son cadenas.

```python
async def replace_tags():
    form = Http.client("catalog").asForm()
    result = await form.put("/products/42/tags", data=[("tag", "new"), ("tag", "sale")])
    return result.throw().status()
```

`asForm()` reserva esa cadena para datos de formulario. Los pares envían `tag=new&tag=sale` en ese orden. Si usas `json=` o `content=` en una cadena marcada con `asForm()`, el cliente lanza `HttpRequestException`. Cuando declares manualmente el tipo del formulario, usa `application/x-www-form-urlencoded` y UTF-8 si incluyes un charset.

## Enviar texto, subir bytes y descargar archivos

```python
async def save_note(text: str):
    result = await Http.client("catalog").put(
        "/products/42/note",
        content=text.encode("utf-8"),
        headers={"Content-Type": "text/plain; charset=utf-8"},
    )
    return result.throw().status()
```

`content=` envía un objeto `bytes` tal como se recibe. Para texto, elige la codificación y anuncia esa misma codificación al servicio. Para XML, por ejemplo, codifica el documento y usa el tipo que indique el proveedor.

```python
async def upload_label(pdf: bytes):
    result = await Http.client("catalog").put(
        "/products/42/label", content=pdf, headers={"Content-Type": "application/pdf"}
    )
    return result.throw().status()


async def download_label() -> bytes:
    result = await Http.client("catalog").get(
        "/products/42/label", headers={"Accept": "application/pdf"}
    )
    result.throw()
    media = (result.header("Content-Type") or "").split(";", 1)[0].strip().lower()
    if result.status() != 200 or media != "application/pdf":
        raise ValueError("Expected a PDF document")
    return result.body()
```

Si tienes los bytes de un PDF, `upload_label` los envía como cuerpo completo. `download_label` comprueba el estado y el tipo de medio antes de devolver los bytes. Respeta los límites de petición y de respuesta del perfil. La versión 1.10.3 recibe el cuerpo completo en memoria y carece de un codificador multipart (`files=`) o un iterador de descarga en streaming. Para leer un archivo del disco con un límite de tamaño, consulta las [recetas de integración](/es/http-client/recipes).

## Compartir cabeceras y cambiarlas en una sola petición

```python
async def translated_products():
    english = Http.client("catalog").acceptJson().withHeaders({"Accept-Language": "en"})
    spanish = await english.get("/products/42", headers={"accept-language": "es"})
    original = await english.get("/products/42")
    return spanish.throw().json("data.name"), original.throw().json("data.name")
```

La primera llamada envía `Accept-Language: es` y la segunda, `Accept-Language: en`. Ambas piden JSON y leen el campo `data.name` que devuelve el catálogo. El orden de precedencia es cabeceras del perfil → métodos de la cadena → `headers=` del envío. Los nombres se comparan sin distinguir mayúsculas y minúsculas. Cada método como `withHeaders()` devuelve una cadena independiente, de modo que puedes reutilizar la original.

Usa nombres válidos para HTTP y valores de texto ASCII imprimible sin espacios en los extremos. Antes de vincular un origen, `withHeaders()` admite `Accept` y `Content-Type`. El máximo de cabeceras combinadas es 16 KiB, incluidas las que añade el cliente. Se reservan `Authorization`, `Cookie`, `Cookie2`, `Host`, `Content-Length`, `Transfer-Encoding`, `Connection`, `Keep-Alive`, `Proxy-Authorization`, `Proxy-Authenticate`, `Proxy-Connection`, `TE`, `Trailer`, `Upgrade`, `Accept-Encoding` y `Expect`.

## Autenticar peticiones

Selecciona el perfil o fija el origen con `baseUrl()` antes de adjuntar credenciales. Recibe los secretos en tiempo de ejecución, por ejemplo desde el gestor de secretos de la aplicación. Las cabeceras declaradas en el perfil se guardan en la caché de configuración.

### Token Bearer

```python
async def private_product(token: str):
    catalog = Http.client("catalog").withToken(token)
    result = await catalog.get("/products/42")
    return result.throw().json()
```

`withToken` forma `Authorization: Bearer …`. El proveedor entrega el token. Pasa solo su valor, en ASCII imprimible sin espacios.

### Autenticación básica

```python
async def supplier_product(username: str, password: str):
    catalog = Http.client("catalog").withBasicAuth(username, password)
    result = await catalog.get("/products/42")
    return result.throw().json()
```

Orionis codifica `usuario:contraseña` en UTF-8 y Base64 y forma la cabecera `Authorization: Basic …`. El nombre de usuario debe estar libre de dos puntos. Pasa las dos credenciales como texto imprimible.

### Clave de API en una cabecera

```python
async def partner_product(api_key: str):
    catalog = Http.client("catalog").withHeaders({"X-API-Key": api_key})
    result = await catalog.get("/products/42")
    return result.throw().json()
```

Usa el nombre que indique el proveedor. La clave solo queda en la cadena derivada y sus envíos. Evita poner secretos en la URL o imprimir las cabeceras de autenticación.

## Ajustar cuánto puede tardar una petición

```python
async def check_stock():
    catalog = Http.client("catalog").timeout(2).connectTimeout(1).deadline(4)
    result = await catalog.get("/products/42/stock")
    return result.throw().json("stock")
```

Los valores son segundos positivos. `timeout(2)` aplica hasta 2 s a las fases de conexión, lectura, escritura y espera en el pool, respetando el techo de cada fase. `connectTimeout(1)` fija luego el límite de conexión en 1 s. `deadline(4)` da 4 s al conjunto de la operación, incluida la espera. Estos dos últimos setters rechazan valores superiores al máximo del perfil. Consulta los comportamientos de [concurrencia y cancelación](/es/http-client/runtime) y los ejemplos de [cada método HTTP](/es/http-client/requests#get).
