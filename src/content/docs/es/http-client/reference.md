---
title: "Cliente HTTP saliente"
description: "Consulta APIs externas con Http o IHttpManager, configura destinos y límites, inspecciona respuestas y prueba integraciones con Http.fake."
editUrl: true
lastUpdated: false
---

Utiliza `Http` de `orionis.support.facades` o inyecta `IHttpManager` de `orionis.http.client` para consultar una API externa. Ambos utilizan el cliente asíncrono administrado por la aplicación en Orionis. Espera el método terminal de petición para recibir una `ClientResponse` con el cuerpo en memoria.

## Configurar destinos y perfiles

Utiliza el destino y perfil saliente ya configurados para tu integración. La sección `http_client` gobierna esas llamadas, independientemente de la política HTTP entrante. Si el destino es nuevo, añade su origen y perfil sin eliminar entradas existentes. El bloque dotenv siguiente es una referencia mínima para una integración CRM, no un reemplazo de la lista de orígenes ni del mapa de perfiles actuales.

```dotenv
HTTP_CLIENT_ALLOWED_ORIGINS="list:['https://crm.example.com']"
HTTP_CLIENT_CLIENTS="dict:{'crm': {'base_url': 'https://crm.example.com/api'}, 'crm_search': {'base_url': 'https://crm.example.com/api', 'connect_timeout': 1.0, 'deadline': 4.0, 'max_response_bytes': 262144}}"
```

Si la integración ya está configurada, no necesitas generar configuración ni reiniciar. Aplica cambios deliberados de política mediante el flujo existente de recarga/reinicio y [configuración compilada](/es/application/paths-and-caching). Los ajustes del core funcionan sin archivo local; `bootstrap:config http_client` es solo una ayuda opcional si realmente falta una plantilla editable.

`Http.client("crm")` selecciona un perfil con nombre. Los perfiles admiten `HttpClientProfile` de `orionis.foundation.config.http_client` o un diccionario con las mismas claves. `base_url` es obligatorio. Los campos opcionales son `headers`, `connect_timeout`, `read_timeout`, `write_timeout`, `pool_timeout`, `deadline`, `max_request_bytes` y `max_response_bytes`. Los límites omitidos se heredan de la política de aplicación y los del perfil deben respetarla.

La autorización compara esquema, host y puerto normalizados. La lista autoriza el origen completo. El prefijo de ruta del perfil se antepone a las rutas solicitadas, por lo que `crm.get("/contacts/42")` utiliza `https://crm.example.com/api/contacts/42`. El prefijo organiza las peticiones de esa integración. Una llamada sin base, como `Http.get("https://crm.example.com/api/contacts/42")`, utiliza una URL absoluta de un origen permitido.

Solo un script independiente que administra el ciclo de vida de la aplicación debe iniciarla y cerrarla. Aquí verifica que ambos accesos resuelven el mismo gestor.

```python
from orionis.http.client import IHttpManager
from orionis.support.facades import Http

async def check_manager(app):
    await app.boot()
    try:
        manager = await app.make(IHttpManager)
        assert await Http.resolve() is manager
    finally:
        await app.aclose()
```

## Enviar peticiones desde un servicio

El contenedor puede inyectar `IHttpManager` en una acción, comando o servicio. Mantén el tipo inyectable disponible en ejecución. Por ejemplo, guarda este servicio en `app/services/contact_lookup.py`.

```python
from orionis.http.client import IHttpManager


class ContactLookup:
    """Read contacts from the configured CRM integration."""

    def __init__(self, http: IHttpManager) -> None:
        """Store the application-managed client.

        Parameters
        ----------
        http : IHttpManager
            Outbound HTTP manager supplied by the container.

        Returns
        -------
        None
            Retain the manager for later requests.
        """
        self._http = http

    async def find(self, token: str) -> object:
        """Fetch the example contact using its bearer credential.

        Parameters
        ----------
        token : str
            Credential issued for this integration.

        Returns
        -------
        object
            Decoded data object returned by the CRM.
        """
        crm = self._http.client("crm").withToken(token).acceptJson()
        reply = await crm.connectTimeout(2).deadline(8).get("/contacts/42")
        return reply.throw().json("data")
```

En una aplicación arrancada, la fachada ofrece las mismas operaciones mediante `Http.client("crm")`. Fija el destino mediante un perfil con nombre o `Http.baseUrl(...)` antes de adjuntar credenciales con `withToken()` o `withBasicAuth()`. Los encabezados ordinarios utilizan `withHeaders(...)`. Mantén las credenciales fuera de los encabezados de perfiles compilados cuando su duración pertenezca a una llamada.

En una prueba del servicio, prepara una respuesta por método HTTP. Todas las peticiones quedan dentro de la simulación, incluida la eliminación.

```python
from orionis.support.facades import Http

async def check_methods():
    url = "https://catalog.example.com/products/42"
    verbs = ("GET", "HEAD", "OPTIONS", "QUERY", "POST", "PUT", "PATCH", "DELETE")
    fixtures = {(verb, url): Http.response(status=204) for verb in verbs}
    fixtures["GET", url] = [Http.response(status=204), Http.response(status=204)]
    async with Http.fake(fixtures) as fake:
        await Http.get(url)
        await Http.head(url)
        await Http.options(url)
        await Http.query(url, json={"fields": ["stock"]})
        await Http.post(url, json={"stock": 5})
        await Http.put(url, json={"stock": 8})
        await Http.patch(url, json={"stock": 4})
        await Http.delete(url)
        await Http.send("GET", url)
        fake.assertSentCount(9)
```

## Componer builders independientes

Los métodos de `PendingRequest`, como `acceptJson()`, `withHeaders()`, `withToken()`, `asForm()`, `timeout()` y `deadline()`, son síncronos y devuelven un builder nuevo. Conserva el builder devuelto para utilizar sus cambios. Derivar uno autenticado deja el original disponible para otra operación. Un builder con base conserva su URL seleccionada.

<a id="response-byte-limit"></a>

`maxResponseBytes(limit: int)` devuelve un `PendingRequest` nuevo con el menor valor entre `limit` y el límite actual de respuesta en bytes. Puedes usar `Http.maxResponseBytes(limit)` para el cliente predeterminado o llamar al método en un cliente con nombre. Repetir la llamada solo permite reducir el límite. Un cero, un número negativo, un booleano o una fracción producen `HttpRequestException` de inmediato. Si la respuesta **supera** el límite efectivo, se lanza `HttpSizeLimitException`. [Comprueba ambos casos sin acceso a la red](/es/http-client/testing#response-byte-test).

Espera `get()`, `head()`, `options()`, `query()`, `post()`, `put()`, `patch()`, `delete()` o `send(method, url, ...)`. Los métodos terminales admiten estas opciones de petición.

| Opción | Valor |
| --- | --- |
| `params=` | Mapping o pares ordenados de nombres y valores de consulta de tipo texto, incluidos nombres repetidos. |
| `headers=` | Encabezados adicionales de la petición. |
| `json=` | Cuerpo compatible con JSON, con su tipo de medio JSON. |
| `data=` | Mapping o pares de textos codificados como formulario URL-encoded. |
| `content=` | `bytes` sin transformar, con `Content-Type` para el formato esperado. |

Selecciona como máximo una representación del cuerpo. Con `asForm()`, utiliza `data=`. `query()` y `send("QUERY", ...)` requieren un cuerpo explícito. Para QUERY con contenido sin transformar, proporciona un tipo de medio concreto y utiliza `content=b""` cuando la integración defina una consulta vacía.

Cada envío realiza un intento. El llamador recibe las redirecciones como respuestas 3xx y puede inspeccionar `Location` antes de elegir la siguiente operación. Planifica los reintentos en la integración según la idempotencia de la operación y el tiempo restante. Cada petición gestiona las cookies de forma independiente. Consulta los campos `Set-Cookie` repetidos con `headerValues(...)` cuando la integración los necesite.

En un servicio, lee las credenciales de la configuración y úsalas solo con el proveedor de confianza.

```python
from orionis.support.facades import Http

async def submit(user, password):
    provider = Http.baseUrl("https://catalog.example.com")
    form = provider.withBasicAuth(user, password).asForm()
    return await form.withHeaders({"X-Source": "web"}).post(
        "/search", data={"sku": "NB-42"},
    )
```

## Leer y clasificar respuestas

`ClientResponse` contiene un cuerpo completo y limitado en memoria. El stream de respuesta del transporte ya se ha liberado cuando retorna el método terminal.

| Método | Resultado |
| --- | --- |
| `status()` | Estado HTTP entero. |
| `ok()` | Si el estado es exactamente `200`. |
| `successful()` | Si el estado pertenece al rango 2xx. |
| `clientError()`, `serverError()`, `failed()` | Comprobaciones de 4xx, 5xx o ambas categorías. |
| `throw()` | Devuelve la respuesta para encadenar o lanza `HttpStatusException` ante 4xx/5xx. |
| `body()`, `text()` | Bytes en memoria o texto con el charset declarado, UTF-8 por defecto. |
| `json()` | Decodifica el documento JSON. |
| `json("data.name", default=None)` | Recorre claves de diccionario y utiliza el valor explícito cuando falta una clave. |
| `header(name, default=None)` | Primer valor del encabezado solicitado. |
| `headerValues(name)` | Todos los valores coincidentes como tupla. |
| `headers()` | Pares de encabezados en orden de recepción, incluidos duplicados. |

Una ruta JSON ausente lanza `KeyError` cuando omites `default`. Las rutas con puntos recorren claves de objetos. Un JSON inválido o un charset no admitido lanza `HttpDecodeException`. La `ClientResponse` saliente es distinta de una `Response` del servidor. Devuelve los datos seleccionados mediante `response.json(...)` al presentar el resultado externo al cliente de tu aplicación.

Compara una respuesta normal con dos errores sin llamar al proveedor. Una cabecera repetida puede contener varios valores.

```python
from orionis.support.facades import Http

async def check_responses():
    url = "https://catalog.example.com/status"
    tags = [("X-Tag", "a"), ("X-Tag", "b")]
    replies = [
        Http.response("ready", headers=tags),
        Http.response(status=404),
        Http.response(status=503),
    ]
    async with Http.fake({("GET", url): replies}):
        result = await Http.get(url)
        assert result.ok() and result.successful()
        assert result.status() == 200
        assert result.text() == "ready" and result.body() == b"ready"
        assert result.headers() and result.header("X-Tag") is not None
        assert result.headerValues("X-Tag") == ("a", "b")
        missing = await Http.get(url)
        assert missing.failed() and missing.clientError()
        busy = await Http.get(url)
        assert busy.serverError()
```

## Limitar tiempo, tamaño y concurrencia

La configuración oficial consume las siguientes variables.

| Variable | Predeterminado |
| --- | --- |
| `HTTP_CLIENT_CONNECT_TIMEOUT` | `5` segundos |
| `HTTP_CLIENT_READ_TIMEOUT` | `5` segundos de inactividad de lectura |
| `HTTP_CLIENT_WRITE_TIMEOUT` | `5` segundos de inactividad de escritura |
| `HTTP_CLIENT_POOL_TIMEOUT` | `2` segundos |
| `HTTP_CLIENT_DEADLINE` | `15` segundos para la operación completa |
| `HTTP_CLIENT_MAX_REQUEST_BYTES` | `1048576` bytes |
| `HTTP_CLIENT_MAX_RESPONSE_BYTES` | `4194304` bytes |
| `HTTP_CLIENT_MAX_CONNECTIONS` | `32` |
| `HTTP_CLIENT_MAX_KEEPALIVE_CONNECTIONS` | `16` |
| `HTTP_CLIENT_KEEPALIVE_EXPIRY` | `5` segundos |
| `HTTP_CLIENT_MAX_IN_FLIGHT` | `32` operaciones activas por event loop |
| `HTTP_CLIENT_MAX_PENDING` | `64` operaciones en espera por event loop |

El deadline incluye preparación, admisión, transporte y lectura completa de la respuesta. `timeout(seconds)` fija cada fase de E/S dentro de su límite configurado. `connectTimeout(seconds)` y `deadline(seconds)` rechazan valores superiores a sus límites. Los tiempos deben ser positivos y finitos. Los límites de bytes se aplican al cuerpo codificado de la petición y a la respuesta recopilada. Los perfiles pueden reducir sus presupuestos.

El runtime HTTP o CLI existente posee el arranque del pool, las operaciones admitidas y su limpieza final. Un controlador, servicio o comando que utiliza esta integración no llama por su cuenta a `app.boot()` ni a `app.aclose()`. La gestión independiente de un proceso sin servidor ni consola es otra integración descrita en [ciclo de vida](/es/application/lifecycle), no preparación necesaria para este servicio.

Define tiempos de espera cortos para una consulta al catálogo y limita la respuesta a un MiB.

```python
from orionis.support.facades import Http

async def lookup():
    client = Http.client("catalog").connectTimeout(2).timeout(5)
    return await client.deadline(8).maxResponseBytes(1_048_576).get("/products/42")
```

## Manejar fallos del cliente

Importa las excepciones desde `orionis.http.client.exceptions` y captura la categoría que pueda resolver tu integración.

| Excepción | Significado |
| --- | --- |
| `HttpConfigurationException` | Política inválida o perfil desconocido. |
| `HttpRequestException` | Declaración de petición inválida o límite configurable superado. |
| `HttpDestinationException` | Destino inválido o no autorizado. |
| `HttpCapacityException` | Capacidad de admisión agotada. |
| `HttpClosedException` | Trabajo solicitado después del cierre de su propietario. |
| `HttpTimeoutException` | Fase o deadline agotados, identificados mediante `phase`. |
| `HttpTransportException` | Fallo anterior a recibir la respuesta completa, identificado mediante `category`. |
| `HttpSizeLimitException` | Tamaño de petición o respuesta superado, identificado mediante `direction`. |
| `HttpStatusException` | `throw()` encontró 4xx/5xx y conserva la respuesta independiente en `response`. |
| `HttpDecodeException` | Falló la decodificación del cuerpo. |
| `HttpFakeException` | Fixture inválido o ausente en un fake activo. |

Estas excepciones heredan de `HttpClientException`. La cancelación del llamador se propaga como `asyncio.CancelledError` tras la limpieza. Resuelve los errores de transporte y estados remotos según la política pública de tu integración. Consulta [excepciones HTTP](/es/http/exceptions) para los fallos de peticiones entrantes.

## Probar una integración con Http.fake

Conserva la configuración CRM anterior y guarda este test en `tests/test_contact.py`. Ejecútalo con `uv run orionis tests` para que el runner inicialice la aplicación y su cliente.

```python
from orionis.support.facades import Http
from orionis.test import TestCase


class TestContact(TestCase):
    """Verify contact lookup with an application-managed fake."""

    async def testContactName(self) -> None:
        """Read the fixture through a builder created before the fake.

        Returns
        -------
        None
            Confirm the selected contact and recorded request.
        """
        crm = Http.client("crm")
        async with Http.fake({
            ("GET", "https://crm.example.com/api/contacts/42"):
                Http.response({"data": {"name": "Ana"}}),
        }) as fake:
            reply = await crm.get("/contacts/42")
            self.assertEqual(reply.throw().json("data.name"), "Ana")
            fake.assertSentCount(1)
            fake.assertSent(lambda sent: sent.method == "GET")
```

`Http.fake()` selecciona un transporte estricto para el contexto de ejecución actual, incluidos builders creados antes. Los fixtures utilizan como clave el método y la URL preparada completa, con sus parámetros de consulta. Un valor puede ser una `Http.response(...)` reutilizable, una secuencia ordenada de resultados o una excepción pública del cliente. Los intentos sin coincidencia lanzan `HttpFakeException`. La preparación, la autorización de destinos y los límites siguen aplicándose. Espera el trabajo de tareas hijas dentro del tiempo de vida del fake antes de salir de su contexto.

Continúa con [controladores](/es/http/controllers), [respuestas](/es/http/responses) y la [referencia de API](https://api.orionis-framework.com/orionis.http.client.html).
