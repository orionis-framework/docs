---
title: "Concurrencia y ciclo de vida"
description: "Ejecuta llamadas concurrentes con capacidad acotada, interpreta los tiempos de espera y gestiona el arranque y el cierre según el entorno."
editUrl: true
lastUpdated: false
---

Un controlador puede reutilizar el cliente que devuelve `Http.client("catalog")` para varias operaciones. Cada envío tiene su propio plazo y su propia respuesta. Cuando el ciclo de vida de Orionis está activo, las llamadas compatibles del mismo bucle de eventos reutilizan conexiones. Configura la [integración del catálogo](/es/http-client/configuration) antes de probar estos ejemplos.

## Identificar quién arranca y cierra el cliente

| Dónde se ejecuta el código | Quién gestiona los recursos |
| --- | --- |
| Controlador HTTP o middleware con lifespan ASGI | Orionis prepara el cliente al arrancar la aplicación y lo cierra al apagarla. El primer envío real inicializa el grupo de conexiones o *pool*. Las peticiones entrantes de ese worker pueden reutilizarlo. |
| Aplicación RSGI con Granian | Los hooks de arranque y cierre asocian el pool al bucle de eventos del worker. |
| Comando Reactor | El entorno CLI gestiona los recursos durante el comando. Inyecta el gestor o usa la fachada dentro de la ejecución. Espera a las tareas hijas antes de salir. |
| Script independiente o proceso en segundo plano que arrancas tú | Llama a `await app.boot()` y ejecuta `await app.aclose()` en un `finally` en el mismo bucle de eventos. |
| Despacho HTTP directo sin el ciclo de vida del servidor | Un envío sin ciclo de vida activo puede usar un transporte temporal que se cierra al terminar la operación. Usa el ciclo de vida habitual de la aplicación para reutilizar conexiones. |

Cada pool pertenece a una aplicación, un proceso y un bucle de eventos. Los procesos worker del servidor tienen sus propios pools y límites. Usa el cliente de la aplicación que ejecuta el trabajo. Los [ejemplos de integración](/es/http-client/integrations) muestran cómo inyectar el gestor.

### Ejecutar un script desde la terminal

Guarda este archivo como `read_product.py` junto a `reactor` y ejecuta `python read_product.py` con el entorno del proyecto activo. Usa el perfil de un catálogo real que controles y que devuelva `{"data":{"name":"Notebook"}}`. También puedes sustituir el envío por una [simulación](/es/http-client/testing) para probarlo localmente. El script imprime el nombre del producto.

```python
import asyncio

from bootstrap.app import app
from orionis.http.client import IHttpManager


async def main() -> None:
    await app.boot()
    try:
        http = await app.make(IHttpManager)
        result = await http.client("catalog").get("/products/42")
        print(result.throw().json("data.name"))
    finally:
        await app.aclose()


if __name__ == "__main__":
    asyncio.run(main())
```

## Limitar el trabajo concurrente

Por ejemplo, puedes consultar productos con identificadores distintos en grupos de cuatro. Este servicio se invoca después del arranque. Cada grupo termina antes de iniciar el siguiente, de modo que incluso una lista de miles de identificadores crea como máximo cuatro tareas de petición a la vez. Con la respuesta anterior, `await product_names(http, [42])` devuelve `{42: "Notebook"}`.

```python
import asyncio
from itertools import batched

from orionis.http.client import IHttpManager


async def product_names(http: IHttpManager, ids: list[int]) -> dict[int, str]:
    catalog = http.client("catalog").acceptJson().connectTimeout(1).deadline(4)
    names = {}
    for batch in batched(ids, 4):
        async with asyncio.TaskGroup() as group:
            tasks = {
                key: group.create_task(catalog.get(f"/products/{key}"))
                for key in batch
            }
        for key, task in tasks.items():
            names[key] = task.result().throw().json("data.name")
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

## Leer el registro de cada intento

Habilita el nivel INFO del logger Python `orionis.http.client` para ver un registro por intento que llega al lector de respuestas. Un mensaje típico tiene este formato.

```text
HTTP client=catalog method=GET result=response status=200 duration=0.012345 attempt=1
```

El mensaje incluye el perfil, el método, el resultado (`response`, `error` o `cancelled`), el estado si existe y los segundos transcurridos en el transporte y el lector. Un 503 recibido registra `response`. Consulta el tipo de excepción y `phase` o `category` para diagnosticar el fallo. El registro omite URL, parámetros, cabeceras y cuerpos. Para medir el tiempo que experimenta el llamador, mide alrededor del `await`, ya que el registro no incluye el tiempo de cola anterior al intento.

## Comprobar la compatibilidad del transporte

### El transporte de un intento

`IHttpTransport`, exportado por `orionis.http.client.contracts`, define el ciclo de vida de cada intento saliente y el del propio transporte. Su método síncrono `open(request)` recibe un `PreparedRequest` y devuelve un gestor de contexto asíncrono. En `async with transport.open(request) as raw`, `raw` es un `TransportResponse`. Dentro del contexto puedes leer su estado entero `status`, los pares ordenados de `headers` (que admiten nombres repetidos) y el iterador asíncrono de bytes `chunks`. Al salir se libera la respuesta. Después, el runtime espera `transport.aclose()` en el bucle de eventos propietario.

El gestor nativo crea el transporte HTTPX directamente. Registrar un binding de `IHttpTransport` en el contenedor por sí solo no lo sustituye. Las pruebas de aplicación pueden proporcionar respuestas con [`Http.fake()`](/es/http-client/testing).

### Comportamiento de HTTPX

- **TLS y proxies.** El transporte HTTPX usa HTTPS, verifica el certificado del servidor y se comunica por HTTP/1.1. Tanto el contexto TLS como el transporte usan `trust_env=False`. La configuración pública de Orionis no permite seleccionar un proxy, proporcionar un certificado de cliente para TLS mutuo, desactivar la verificación de certificados ni habilitar HTTP/2.
- **Compresión y tamaño.** Orionis fija la cabecera `Accept-Encoding: identity`. Al recibir una respuesta con cuerpo, admite que falte `Content-Encoding` o que valga `identity`. Por ejemplo, si recibe `Content-Encoding: gzip`, el propio envío lanza `HttpDecodeException`. El cliente almacena la descarga completa dentro del límite configurado. Para una exportación grande, usa un endpoint paginado o acotado. Esta versión no ofrece descarga en streaming ni subida multipart.
- **Redirecciones, cookies e intentos.** Cada envío realiza un intento. La aplicación recibe directamente el 3xx y su cabecera `Location`. Los valores de `Set-Cookie` siguen disponibles como cabeceras. El cliente no guarda las cookies ni reintenta los envíos automáticamente. [Peticiones](/es/http-client/requests) · [Respuestas y errores](/es/http-client/responses)
