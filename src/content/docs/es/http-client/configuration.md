---
title: "Configurar integraciones"
description: "Autoriza un origen HTTPS, da nombre a tu primer cliente y ajusta los límites de cada servicio."
editUrl: true
lastUpdated: false
---

Parte de la política `http_client` que ya utiliza tu aplicación Orionis existente. Conserva sus destinos, perfiles y presupuestos. Una integración nueva necesita un **origen** autorizado (esquema, servidor y puerto opcional) y puede tener un **nombre de perfil**. Con `catalog` configurado, los servicios pueden ejecutar `await Http.client("catalog").get("/products/42")`. La lista predeterminada de orígenes está vacía.

## Crear el perfil del catálogo

Si el perfil del catálogo ya funciona, no necesitas generar configuración. El core lee el entorno aunque no exista un archivo local. Solo si el proyecto necesita una plantilla editable y falta `config/http_client.py`, puedes ejecutar este comando opcional desde su raíz:

```shell
uv run orionis bootstrap:config http_client
```

Para un `config/http_client.py` personalizado deliberadamente, esta referencia mínima conserva los campos de entorno y define valores alternativos para el catálogo. Es una alternativa de configuración, no una instrucción para reemplazar tu archivo o sus colecciones. Incorpora el destino y perfil nuevos a la política existente. Los demás valores proceden del framework. Utiliza el dominio real para llamadas de red, o el de ejemplo con la [prueba opcional](/es/http-client).

```python
from dataclasses import dataclass, field

from orionis.environment import Env
from orionis.foundation.config.http_client import HttpClientConfig, HttpClientProfile


@dataclass(frozen=True, kw_only=True)
class BootstrapHttpClient(HttpClientConfig):
    """Read the catalog policy from the application's environment."""

    allowed_origins: tuple[str, ...] | list[str] = field(
        default_factory=lambda: Env.get(
            "HTTP_CLIENT_ALLOWED_ORIGINS", ("https://catalog.example.com",),
        ),
    )
    clients: dict[str, HttpClientProfile | dict[str, object]] = field(
        default_factory=lambda: Env.get(
            "HTTP_CLIENT_CLIENTS",
            {"catalog": HttpClientProfile(base_url="https://catalog.example.com")},
        ),
    )
```

Al usar `catalog`, la ruta `/products/42` se resuelve como `https://catalog.example.com/products/42`. Con solo autorizar el origen ya puedes usar la URL absoluta o `Http.baseUrl(...)`. Registrar también un perfil permite utilizar su nombre y compartir opciones entre las llamadas de una integración.

- `https://catalog.example.com:8443` es otro origen. Inclúyelo explícitamente si el servicio escucha en ese puerto. El puerto HTTPS `443` equivale al predeterminado.
- `base_url` admite un prefijo de ruta. Con `https://catalog.example.com/v2`, `.get("/products/42")` apunta a `https://catalog.example.com/v2/products/42`. `allowed_origins` autoriza el origen normalizado, no un límite de rutas; una ruta configurada allí se reduce a su origen. Usa entradas sin ruta para mayor claridad. Cada subdominio tiene su propio origen.
- Orionis admite HTTP y HTTPS. Prefiere HTTPS para cifrar las llamadas al proveedor. La abreviatura IP y puerto, como `127.0.0.1:8080`, selecciona HTTP. Se rechazan credenciales, parámetros de consulta y fragmentos en la configuración base/origen. La lista de destinos es una política de la aplicación; configura también el DNS y las reglas de salida del despliegue.
- Reserva las cabeceras del perfil para valores que puedan guardarse en la configuración compilada. Proporciona tokens y claves en tiempo de ejecución, después de vincular la petición a su origen. [Cabeceras y autenticación](/es/http-client/request-data)

## Dar un plazo más corto a una integración

Si la búsqueda necesita un presupuesto menor que la integración actual, añade `catalog_search` al mapa `clients` existente y conserva todas sus entradas. Este fragmento del campo muestra solo los dos perfiles del catálogo, no el mapa completo de un proyecto en ejecución. Para buscar, usa `Http.client("catalog_search")`, con un plazo de conexión menor, cuatro segundos de duración total y 256 KiB de respuesta. Estos valores deben respetar los límites actuales de la aplicación.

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

## Configurar perfiles en .env

Los valores del core y el archivo de plantilla `config/http_client.py` leen `allowed_origins` y `clients` del entorno. Conserva esos campos para gestionar los perfiles de esta forma. La referencia mínima siguiente contiene los perfiles del catálogo y la búsqueda: al aplicarla a una aplicación existente, incorpora sus entradas sin sobrescribir los demás orígenes o clientes.

```dotenv
HTTP_CLIENT_ALLOWED_ORIGINS="list:['https://catalog.example.com']"
HTTP_CLIENT_CLIENTS="dict:{'catalog': {'base_url': 'https://catalog.example.com'}, 'catalog_search': {'base_url': 'https://catalog.example.com', 'headers': {'Accept': 'application/json'}, 'connect_timeout': 1.0, 'deadline': 4.0, 'max_response_bytes': 262144}}"
```

Usa en un diccionario los mismos nombres de campo que en `HttpClientProfile`. Los diccionarios de Python existentes pueden convivir con perfiles tipados en `clients`. Orionis valida los orígenes, las cabeceras y los límites en ambos formatos.

## Valores predeterminados de la aplicación

Estas variables controlan la política global mediante los valores del core o la configuración de plantilla. Cambia solo los ajustes necesarios para la integración. Por ejemplo, `HTTP_CLIENT_READ_TIMEOUT=float:2.5` permite 2,5 segundos de inactividad de lectura. Aplica los cambios deliberados mediante el flujo actual de recarga y configuración compilada; no necesitas reiniciar para utilizar un cliente ya configurado. Los plazos se expresan en segundos. Usa enteros para los límites de bytes y capacidad.

| Campo | Variable de entorno | Valor inicial | Qué controla |
| --- | --- | --- | --- |
| `allowed_origins` | `HTTP_CLIENT_ALLOWED_ORIGINS` | `()` | Orígenes HTTP o HTTPS normalizados que puede contactar la aplicación. Acepta una tupla o lista. |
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

Para reducir el límite de respuesta en una petición concreta, llama a [`maxResponseBytes(limit)`](/es/http-client/reference#response-byte-limit) en el builder. Siguen vigentes los límites de aplicación y de perfil.

Define tiempos de espera cortos para una consulta al catálogo y limita la respuesta a un MiB.

```python
from orionis.support.facades import Http

async def lookup():
    client = Http.client("catalog").connectTimeout(2).timeout(5)
    return await client.deadline(8).maxResponseBytes(1_048_576).get("/products/42")
```

## Configurar desde el código de arranque

Si el proyecto ya define esta política en `bootstrap/app.py`, puedes pasar los mismos campos a su instancia de aplicación existente **antes** de `app.create()`. Es una alternativa a la configuración de entorno, no otro paso de preparación para un controlador o servicio. Conserva las demás entradas de la política:

```python
from orionis.foundation.config.http_client import HttpClientProfile

app.withConfigHttpClient(
    allowed_origins=["https://catalog.example.com"],
    clients={"catalog": HttpClientProfile(base_url="https://catalog.example.com")},
)
```

Cuando Orionis carga la configuración desde los archivos, los campos descubiertos tienen prioridad sobre los valores de los setters. Elige un único lugar para mantener esta política. Por ejemplo, un `BootstrapHttpClient` descubierto con `allowed_origins` vacío puede reemplazar la lista indicada durante el arranque. Aplica los cambios intencionados mediante la recarga habitual de la aplicación. Si utiliza una copia compilada, comprueba las rutas que la invalidan. [Carga de configuración](/es/application/configuration)

Si omites `base_url` o escribes mal el nombre de un argumento al crear un `HttpClientProfile`, Python lanza `TypeError`. Si el perfil usa un origen no autorizado o supera un límite global, Orionis lanza `HttpConfigurationException` al validar la configuración. Si el error ocurre mientras Orionis carga `config/http_client.py`, puede aparecer como `RuntimeError`. La causa original en el traceback indica qué debes corregir.

Si `Http.client("catalog")` lanza `HttpConfigurationException`, comprueba que `catalog` figure en `clients`. Si una petición lanza `HttpDestinationException`, comprueba el destino de esa llamada. [Enviar peticiones](/es/http-client/requests)

Finaliza el arranque después de definir todas las opciones en el constructor existente.

```python
app.create()
```
