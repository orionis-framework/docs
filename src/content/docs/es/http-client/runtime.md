---
title: "Concurrencia y ciclo de vida"
description: "Ejecuta llamadas concurrentes con capacidad acotada, interpreta los tiempos de espera y gestiona el arranque y el cierre según el entorno."
editUrl: true
lastUpdated: false
---

Un controlador puede reutilizar el cliente que devuelve `Http.client("catalog")` para varias operaciones. Cada envío tiene su propio plazo y su propia respuesta. Cuando el ciclo de vida de Orionis está activo, las llamadas compatibles del mismo bucle de eventos reutilizan conexiones. Usa la [integración ya configurada en tu aplicación](/es/http-client/configuration), adaptando el perfil y las rutas ilustrativas y conservando su entorno y bootstrap.

## Identificar quién arranca y cierra el cliente

| Dónde se ejecuta el código | Quién gestiona los recursos |
| --- | --- |
| Controlador HTTP o middleware con lifespan ASGI | Orionis prepara el cliente al arrancar la aplicación y lo cierra al apagarla. El primer envío real inicializa el grupo de conexiones o *pool*. Las peticiones entrantes de ese worker pueden reutilizarlo. |
| Aplicación RSGI con Granian | Los hooks de arranque y cierre asocian el pool al bucle de eventos del worker. |
| Comando nativo de la aplicación (`uv run orionis ...`) | El entorno CLI gestiona los recursos durante el comando. Inyecta el gestor o usa la fachada dentro de la ejecución. Espera a las tareas hijas antes de salir. |
| Servicio, comando, job o prueba nativa de la aplicación existente | Deja la propiedad al runtime Orionis activo. El modo headless independiente es una [integración de ciclo de vida](/es/application/lifecycle) separada, no preparación para estos ejemplos. |
| Despacho HTTP directo sin el ciclo de vida del servidor | Un envío sin ciclo de vida activo puede usar un transporte temporal que se cierra al terminar la operación. Usa el ciclo de vida habitual de la aplicación para reutilizar conexiones. |

Cada pool pertenece a una aplicación, un proceso y un bucle de eventos. Los procesos worker del servidor tienen sus propios pools y límites. Usa el cliente de la aplicación que ejecuta el trabajo. Los [ejemplos de integración](/es/http-client/integrations) muestran cómo inyectar el gestor.

## Precargar las dependencias del transporte

En un servicio asíncrono que recibe `http: IHttpManager` de `orionis.http.client`, llama a `await http.preload()` para anticipar las importaciones que haría el primer envío. El gestor carga las dependencias en un hilo de trabajo. Los pools siguen creándose bajo demanda y la precarga no envía peticiones, por lo que su éxito no comprueba la disponibilidad del destino.

Cuando [SSR de Inertia](/es/inertia/rendering) tiene una `ssr_url` configurada, Orionis ya espera esa precarga al preparar el renderizador. La primera petición real sigue siendo la que establece la conexión.

Un hook de inicio puede precargar el gestor inyectado antes de la primera consulta.

```python
from orionis.http.client import IHttpManager

async def warm_up(http: IHttpManager):
    await http.preload()
```

<a id="ejecutar-un-script-desde-la-terminal"></a>
### Ejecutar un comando de la aplicación

Como comprobación CLI opcional, guarda el siguiente comando en una ruta libre `app/console/commands/read_product_command.py` y ejecuta `uv run orionis catalog:read-product`. Utiliza la integración existente y el ciclo de vida gestionado por el CLI. Conserva el descubrimiento de comandos y bootstrap actuales. Usa un catálogo que controles y que devuelva `{"data":{"name":"Notebook"}}`, o comprueba la misma llamada mediante una [simulación en un test nativo](/es/http-client/testing) sin tráfico de red.

```python
# Preserve native TestCase assertions and runtime dependency-injection annotations.
"""Use the existing application's configured outbound HTTP integration."""

from orionis.console.base import BaseCommand
from orionis.http.client import IHttpManager


class ReadProductCommand(BaseCommand):
    """Read a catalog product through the application's native command."""

    signature = "catalog:read-product"
    description = "Read a product through the configured catalog integration."

    async def handle(self, http: IHttpManager) -> None:
        """Read and display the product within the native CLI lifecycle.

        Parameters
        ----------
        http : IHttpManager
        Application-managed outbound client supplied by the container.

        Returns
        -------
        None
        Complete the operation within the existing application runtime.
        """
        result = await http.client("catalog").get("/products/42")
        self.info(str(result.throw().json("data.name")))
```

## Limitar el trabajo concurrente

Por ejemplo, puedes consultar productos con identificadores distintos en grupos de cuatro. Este servicio se invoca después del arranque. Cada grupo termina antes de iniciar el siguiente, de modo que incluso una lista de miles de identificadores crea como máximo cuatro tareas de petición a la vez. Con la respuesta anterior, `await product_names(http, [42])` devuelve `{42: "Notebook"}`.

```python
# Preserve native TestCase assertions and runtime dependency-injection annotations.
"""Use the existing application's configured outbound HTTP integration."""

import asyncio
from itertools import batched
from orionis.http.client import IHttpManager


async def product_names(http: IHttpManager, ids: list[int]) -> dict[int, str]:
    """Read product names in batches owned by the current task.

    Parameters
    ----------
    http : IHttpManager
    Application-managed outbound client supplied by the container.
    ids : list[int]
    Product identifiers to read in bounded batches.

    Returns
    -------
    dict[int, str]
    Validated names indexed by the requested product identifiers.

    Raises
    ------
    TypeError
    If a returned name is not a string.
    """
    catalog = http.client("catalog").acceptJson()
    names = {}
    for batch in batched(ids, 4):
        async with asyncio.TaskGroup() as group:
            tasks = {
                key: group.create_task(catalog.get(f"/products/{key}")) for key in batch
            }
        for key, task in tasks.items():
            name = task.result().throw().json("data.name")
            if not isinstance(name, str):
                message = "Expected a product name string."
                raise TypeError(message)
            names[key] = name
    return names
```

Cada método de configuración devuelve un cliente independiente. Para cambiar credenciales u opciones de un envío, usa el cliente que devuelve ese método. `TaskGroup` espera a sus tareas. Si una lanza un error de transporte, cancela las demás que sigan en curso y lanza un grupo de excepciones. En este ejemplo, los estados HTTP se comprueban **después** de terminar el grupo. Si necesitas un resultado independiente por producto, captura los fallos esperados dentro de cada tarea y devuelve un resultado para ese identificador.

| Opción | Qué controla bajo carga |
| --- | --- |
| `max_in_flight` (32 por defecto) | Número máximo de operaciones admitidas en un bucle de eventos de la aplicación, compartido por todos sus perfiles. |
| `max_pending` (64) | Los envíos que esperan un hueco se atienden por orden de llegada. Si la cola está llena, un nuevo envío lanza `HttpCapacityException`. El valor 0 rechaza nuevos envíos cuando todos los puestos activos están ocupados. |
| `max_connections` (32) | Límite de conexiones físicas en ese bucle. Una operación admitida aún puede esperar a que haya una conexión disponible. |
| `max_keepalive_connections` (16), `keepalive_expiry` (5 s) | Cuántas conexiones inactivas puede conservar HTTPX y durante cuánto tiempo. |

Empieza por limitar las tareas que crea el código que realiza las llamadas. Ampliar la cola permite que esperen más envíos, pero no aumenta el número de conexiones. La carga total también depende del número de procesos worker desplegados.

## Distinguir una respuesta lenta de un cliente saturado

Los tiempos se expresan en segundos. Cada envío realiza un intento. Con los límites predeterminados del perfil, `catalog.timeout(2).connectTimeout(1).deadline(4)` permite hasta un segundo para conectar y hasta cuatro para toda la operación. `timeout(2)` se aplica a cada fase de E/S sin superar su techo configurado. `connectTimeout()` y `deadline()` rechazan los valores que superen el techo correspondiente del perfil.

| `HttpTimeoutException.phase` | Qué tiempo se agotó | Qué comprobar |
| --- | --- | --- |
| `connect` | Apertura de la conexión (5 s por defecto). | Acceso al host y puerto configurados. |
| `write` | Inactividad durante la escritura (5 s). | Tamaño del envío y si el servicio está recibiendo los datos. |
| `read` | Inactividad durante la lectura (5 s). | Si el servicio deja de entregar datos entre fragmentos. |
| `pool` | Espera de una conexión disponible en HTTPX (2 s). | Número de envíos simultáneos frente a `max_connections`. |
| `deadline` | Plazo total (15 s), incluida la cola, la preparación, la comunicación y la lectura completa. | Puede vencer antes de conectar o mientras aún llegan datos. Revisa la cola y la latencia total del servicio. |

Una cola de espera llena lanza `HttpCapacityException` de inmediato. La cancelación solicitada por el llamador se propaga como `asyncio.CancelledError`. Deja que se propague después de liberar los recursos. En el cierre final, Orionis deja de admitir trabajo para ese pool, despierta a quienes esperan y da cinco segundos a los envíos activos antes de cancelar las operaciones de E/S pendientes. Una tarea que intente otro envío con un ciclo de vida caducado recibe `HttpClosedException`.

Define tiempos de espera cortos para una consulta al catálogo y limita la respuesta a un MiB.

```python
from orionis.support.facades import Http

async def lookup():
    client = Http.client("catalog").connectTimeout(2).timeout(5)
    return await client.deadline(8).maxResponseBytes(1_048_576).get("/products/42")
```

## Leer el registro de cada intento

Habilita el nivel INFO del logger Python `orionis.http.client` para ver un registro por intento que llega al lector de respuestas. Un mensaje típico tiene este formato.

```text
HTTP client=catalog method=GET result=response status=200 duration=0.012345 attempt=1
```

El mensaje incluye el perfil, el método, el resultado (`response`, `error` o `cancelled`), el estado si existe y los segundos transcurridos en el transporte y el lector. Un 503 recibido registra `response`. Consulta el tipo de excepción y `phase` o `category` para diagnosticar el fallo. El registro omite URL, parámetros, cabeceras y cuerpos. Para medir el tiempo que experimenta el llamador, mide alrededor del `await`, ya que el registro no incluye el tiempo de cola anterior al intento.

## Comprobar la compatibilidad del transporte

Verifica la cabecera Accept saliente y dos etiquetas de respuesta sin enviar una petición de red.

```python
from orionis.support.facades import Http

async def check_tags():
    url = "https://catalog.example.com/status"
    tags = [("X-Tag", "a"), ("X-Tag", "b")]
    async with Http.fake({("GET", url): Http.response("ready", headers=tags)}) as fake:
        result = await Http.acceptJson().get(url)
        assert result.text() == "ready"
        assert result.headerValues("X-Tag") == ("a", "b")
        fake.assertSent(
            lambda req: any(
                k.lower() == "accept" and v == "application/json" for k, v in req.headers
            )
        )
```

### El transporte de un intento

`IHttpTransport`, exportado por `orionis.http.client.contracts`, define el ciclo de vida de cada intento saliente y el del propio transporte. Su método síncrono `open(request)` recibe un `PreparedRequest` y devuelve un gestor de contexto asíncrono. En `async with transport.open(request) as raw`, `raw` es un `TransportResponse`. Dentro del contexto puedes leer su estado entero `status`, los pares ordenados de `headers` (que admiten nombres repetidos) y el iterador asíncrono de bytes `chunks`. Al salir se libera la respuesta. Después, el runtime espera `transport.aclose()` en el bucle de eventos propietario.

El gestor nativo crea el transporte HTTPX directamente. Registrar un binding de `IHttpTransport` en el contenedor por sí solo no lo sustituye. Las pruebas de aplicación pueden proporcionar respuestas con [`Http.fake()`](/es/http-client/testing).

En una prueba de contrato, proporciona una petición preparada y un transporte exclusivo de la prueba. Deja los transportes compartidos a cargo de la aplicación.

```python
async def check_transport(transport, request):
    try:
        async with transport.open(request) as reply:
            assert reply is not None
    finally:
        await transport.aclose()
```

### Comportamiento de HTTPX

- **TLS y proxies.** El transporte HTTPX acepta destinos HTTP y HTTPS autorizados y utiliza HTTP/1.1. En HTTPS verifica el certificado del servidor; usa HTTPS para credenciales remotas. Tanto el contexto TLS como el transporte usan `trust_env=False`. La configuración pública de Orionis no permite seleccionar un proxy, proporcionar un certificado de cliente para TLS mutuo, desactivar la verificación de certificados ni habilitar HTTP/2.
- **Compresión y tamaño.** Orionis fija la cabecera `Accept-Encoding: identity`. Al recibir una respuesta con cuerpo, admite que falte `Content-Encoding` o que valga `identity`. Por ejemplo, si recibe `Content-Encoding: gzip`, el propio envío lanza `HttpDecodeException`. El cliente almacena la descarga completa dentro del límite configurado. Para una exportación grande, usa un endpoint paginado o acotado. Esta versión no ofrece descarga en streaming ni subida multipart.
- **Redirecciones, cookies e intentos.** Cada envío realiza un intento. La aplicación recibe directamente el 3xx y su cabecera `Location`. Los valores de `Set-Cookie` siguen disponibles como cabeceras. El cliente no guarda las cookies ni reintenta los envíos automáticamente. [Peticiones](/es/http-client/requests) · [Respuestas y errores](/es/http-client/responses)
