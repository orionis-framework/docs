---
title: "Configurar integraciones"
description: "Autoriza un origen HTTPS, da nombre a tu primer cliente y ajusta los límites de cada servicio."
editUrl: true
lastUpdated: false
---

Una aplicación Orionis empieza con una lista vacía de destinos permitidos. Para consultar el catálogo, autoriza su **origen** (esquema, nombre del servidor y puerto opcional) y asígnale un **nombre de perfil**. Después podrás llamar a `Http.client("catalog").get("/products/42")`. Puedes conservar ese nombre en todos los entornos y cambiar el origen en la configuración del proyecto.

## Crear el perfil del catálogo

Desde el directorio de la aplicación que contiene `reactor`, ejecuta este comando con el Python del proyecto. Crea el archivo si falta y conserva su contenido si ya existe.

```shell
python -B reactor bootstrap:config http_client
```

En `config/http_client.py`, define `allowed_origins` y `clients` dentro de `BootstrapHttpClient`. Este es un archivo mínimo completo. Los demás campos conservan sus valores predeterminados. Sustituye el dominio de ejemplo por el del servicio real antes de abrir una conexión. También puedes hacer la [primera petición](/es/http-client) con el dominio de ejemplo y una respuesta simulada.

```python
from dataclasses import dataclass, field

from orionis.foundation.config.http_client import HttpClientConfig, HttpClientProfile


@dataclass(frozen=True, kw_only=True)
class BootstrapHttpClient(HttpClientConfig):
    allowed_origins: tuple[str, ...] = ("https://catalog.example.com",)
    clients: dict[str, HttpClientProfile | dict[str, object]] = field(
        default_factory=lambda: {
            "catalog": HttpClientProfile(base_url="https://catalog.example.com"),
        },
    )
```

Al usar `catalog`, la ruta `/products/42` se resuelve como `https://catalog.example.com/products/42`. Con solo autorizar el origen ya puedes usar la URL absoluta o `Http.baseUrl(...)`. Registrar también un perfil permite utilizar su nombre y compartir opciones entre las llamadas de una integración.

- `https://catalog.example.com:8443` es otro origen. Inclúyelo explícitamente si el servicio escucha en ese puerto. El puerto HTTPS `443` equivale al predeterminado.
- Añade los prefijos de versión como `/v2` a la ruta de cada petición. Orionis solo acepta el origen en `base_url` y `allowed_origins`. Cada subdominio tiene su propio origen.
- Usa `https://` y un servidor concreto. Omite las credenciales, los parámetros y los fragmentos en la lista de orígenes. Si el servidor tiene varias direcciones, configura también el DNS y las reglas de salida de tu despliegue.
- Reserva las cabeceras del perfil para valores que puedan guardarse en la configuración compilada. Proporciona tokens y claves en tiempo de ejecución, después de vincular la petición a su origen. [Cabeceras y autenticación](/es/http-client/request-data)

## Dar un plazo más corto a una integración

Supón que la búsqueda de productos es opcional y la página puede esperar como máximo cuatro segundos. Sustituye **solo el campo `clients`** de la clase anterior por el siguiente. Los consumidores de `catalog` conservan sus valores. Para buscar, usa `Http.client("catalog_search")`. Este perfil utiliza el mismo origen, reduce el plazo de conexión, limita la operación a cuatro segundos y acepta respuestas de hasta 256 KiB.

```python
clients: dict[str, HttpClientProfile | dict[str, object]] = field(
    default_factory=lambda: {
        "catalog": HttpClientProfile(base_url="https://catalog.example.com"),
        "catalog_search": HttpClientProfile(
            base_url="https://catalog.example.com",
            headers={"Accept": "application/json"},
            connect_timeout=1.0,
            deadline=4.0,
            max_response_bytes=262_144,
        ),
    },
)
```

`HttpClientProfile` solo requiere `base_url`. Pasa los campos por nombre. También puedes indicar `headers`, `connect_timeout`, `read_timeout`, `write_timeout`, `pool_timeout`, `deadline`, `max_request_bytes` y `max_response_bytes`. Omite un tiempo o tamaño para heredar el valor de la aplicación. Cada ajuste puede igualar o reducir ese límite. El número de conexiones, el tiempo de conservación de conexiones inactivas y los límites de admisión se definen para toda la aplicación. Elige un identificador como `catalog_search` y pasa ese nombre exacto a `client()`.

## Configurar perfiles en .env

El archivo generado `config/http_client.py` lee `allowed_origins` y `clients` del entorno. Conserva esos campos de la plantilla para administrar los perfiles desde `.env`. Estas dos líneas configuran los mismos perfiles de catálogo y búsqueda que los ejemplos anteriores.

```dotenv
HTTP_CLIENT_ALLOWED_ORIGINS="list:['https://catalog.example.com']"
HTTP_CLIENT_CLIENTS="dict:{'catalog': {'base_url': 'https://catalog.example.com'}, 'catalog_search': {'base_url': 'https://catalog.example.com', 'headers': {'Accept': 'application/json'}, 'connect_timeout': 1.0, 'deadline': 4.0, 'max_response_bytes': 262144}}"
```

Usa en un diccionario los mismos nombres de campo que en `HttpClientProfile`. Los diccionarios de Python existentes pueden convivir con perfiles tipados en `clients`. Orionis valida los orígenes, las cabeceras y los límites en ambos formatos.

## Valores predeterminados de la aplicación

Con el `config/http_client.py` de la plantilla, estas variables de `.env` ajustan la política de toda la aplicación. Por ejemplo, `HTTP_CLIENT_READ_TIMEOUT=float:2.5` permite 2,5 segundos de inactividad durante la lectura. Reinicia la aplicación para cargar el ajuste. Los tiempos se expresan en segundos y los límites de bytes y capacidad se expresan en enteros.

| Campo | Variable de entorno | Valor inicial | Qué controla |
| --- | --- | --- | --- |
| `allowed_origins` | `HTTP_CLIENT_ALLOWED_ORIGINS` | `()` | Orígenes HTTPS exactos que pueden recibir peticiones. Acepta una tupla o una lista. |
| `clients` | `HTTP_CLIENT_CLIENTS` | `{}` | Perfiles registrados con el nombre que se pasa a `client()`. |
| `connect_timeout` | `HTTP_CLIENT_CONNECT_TIMEOUT` | `5.0` | Tiempo para establecer la conexión. |
| `read_timeout` | `HTTP_CLIENT_READ_TIMEOUT` | `5.0` | Tiempo máximo sin recibir datos durante la lectura. |
| `write_timeout` | `HTTP_CLIENT_WRITE_TIMEOUT` | `5.0` | Tiempo máximo sin poder avanzar durante el envío. |
| `pool_timeout` | `HTTP_CLIENT_POOL_TIMEOUT` | `2.0` | Espera para obtener una conexión del grupo de conexiones. |
| `deadline` | `HTTP_CLIENT_DEADLINE` | `15.0` | Plazo total de la llamada, incluida la espera de admisión, la preparación y la lectura de la respuesta. |
| `max_request_bytes` | `HTTP_CLIENT_MAX_REQUEST_BYTES` | `1_048_576` (1 MiB) | Tamaño máximo del cuerpo codificado de la petición. |
| `max_response_bytes` | `HTTP_CLIENT_MAX_RESPONSE_BYTES` | `4_194_304` (4 MiB) | Tamaño máximo del cuerpo de la respuesta guardado en memoria. |
| `max_connections` | `HTTP_CLIENT_MAX_CONNECTIONS` | `32` | Conexiones máximas por bucle de eventos. |
| `max_keepalive_connections` | `HTTP_CLIENT_MAX_KEEPALIVE_CONNECTIONS` | `16` | Conexiones inactivas que pueden conservarse, desde cero hasta `max_connections`. |
| `keepalive_expiry` | `HTTP_CLIENT_KEEPALIVE_EXPIRY` | `5.0` | Tiempo máximo que se conserva una conexión inactiva para reutilizarla. |
| `max_in_flight` | `HTTP_CLIENT_MAX_IN_FLIGHT` | `32` | Operaciones activas máximas por bucle de eventos. |
| `max_pending` | `HTTP_CLIENT_MAX_PENDING` | `64` | Operaciones que pueden esperar para entrar. Con cero se rechaza de inmediato todo exceso. |

Los dos límites de bytes, `max_connections` y `max_in_flight` deben ser al menos uno. Para ajustar los plazos de una llamada concreta, utiliza `timeout()`, `connectTimeout()` o `deadline()` en su cadena. [Concurrencia y plazos](/es/http-client/runtime)

## Configurar desde el código de arranque

Si el proyecto define su política en `bootstrap/app.py`, pasa los mismos campos a la instancia de aplicación **antes** de `app.create()`.

```python
from orionis.foundation.config.http_client import HttpClientProfile

app.withConfigHttpClient(
    allowed_origins=["https://catalog.example.com"],
    clients={"catalog": HttpClientProfile(base_url="https://catalog.example.com")},
)
```

Cuando Orionis carga la configuración desde los archivos, los campos descubiertos tienen prioridad sobre los valores de los setters. Elige un único lugar para mantener esta política. Por ejemplo, un `BootstrapHttpClient` descubierto con `allowed_origins` vacío puede reemplazar la lista indicada durante el arranque. Reinicia los procesos activos tras cambiar la configuración. Si la aplicación usa una copia compilada, comprueba las rutas que invalidan esa copia. [Carga de configuración](/es/application/configuration)

Si omites `base_url` o escribes mal el nombre de un argumento al crear un `HttpClientProfile`, Python lanza `TypeError`. Si el perfil usa un origen no autorizado o supera un límite global, Orionis lanza `HttpConfigurationException` al validar la configuración. Si el error ocurre mientras Orionis carga `config/http_client.py`, puede aparecer como `RuntimeError`. La causa original en el traceback indica qué debes corregir.

Si `Http.client("catalog")` lanza `HttpConfigurationException`, comprueba que `catalog` figure en `clients`. Si una petición lanza `HttpDestinationException`, comprueba el destino de esa llamada. [Enviar peticiones](/es/http-client/requests)
