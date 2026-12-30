---
title: "HTTP: de la ruta a la respuesta"
description: "Desarrolla rutas HTTP y APIs con Orionis, desde los parámetros y la validación hasta middleware, respuestas, archivos y errores."
editUrl: true
lastUpdated: false
---

La capa HTTP de Orionis ofrece una API común sobre ASGI y RSGI. El kernel prepara las rutas, aplica las políticas HTTP, abre un scope del contenedor e invoca el manejador con sus dependencias. Puedes recibir datos validados y devolver JSON, HTML, archivos, streams o eventos SSE. Las conexiones WebSocket utilizan sus propios manejadores y middleware.

Para entregar una página de Vue, React o Svelte, registra sus rutas en `inertia=`. Las [páginas de Inertia](/es/inertia) comparten los controles de sesión web y negocian HTML o JSON en cada visita. Las rutas API ordinarias conservan su contrato.

Continúa en tu aplicación Orionis activa con Python 3.14 o posterior. Añade el handler a un archivo ya registrado para el contexto HTTP necesario y conserva sus políticas de autenticación y middleware. Las consultas CLI y los clientes siguientes son formas opcionales de comprobar la integración.

Para explorar las operaciones desde el navegador, sigue la [guía de OpenAPI y Swagger UI](/es/openapi). Allí puedes exponer una ruta en el contrato público, probar sus datos de entrada y comparar la respuesta con el esquema.

## Tu primer endpoint JSON

Comprueba que `bootstrap/app.py` registre `api="routes/api.py"` en su llamada a `app.withRouting(...)`. Añade este código al archivo de rutas API registrado.

```python
from orionis.support.facades import Route


async def greeting() -> dict[str, str]:
    """Return the API greeting.

    Returns
    -------
    dict[str, str]
        Greeting serialized by the HTTP kernel.
    """
    return {"message": "Hello, Orionis!"}


Route.get("/api/hello", greeting).name("api.hello")
```

El proceso HTTP existente atiende el handler registrado cuando tu recarga o despliegue habitual incorpora el cambio. Opcionalmente puedes inspeccionar la declaración desde la raíz de la aplicación:

```bash
uv run orionis route:list
```

Invoca `/api/hello` mediante el origen HTTP actual de tu aplicación. El comando curl opcional solo ilustra una dirección local: sustituye ese prefijo por tu origen real y el prefijo del despliegue. En PowerShell puedes utilizar `curl.exe`.

```bash
curl -i http://127.0.0.1:8000/api/hello
```

El resultado es JSON con estado `200` y cuerpo `{"message":"Hello, Orionis!"}`. El prefijo `/api` está escrito en la ruta. Registrar el archivo mediante `withRouting(api=...)` selecciona el contexto API y sus capas de autenticación, independientemente del nombre físico del archivo. Cada endpoint declara su URL completa.

En `bootstrap/app.py`, conserva los archivos de rutas existentes en el mismo registro. Completa la configuración antes de crear la aplicación.

```python
app.withRouting(web="routes/web.py", api="routes/api.py")
app.create()
```

## Elegir el contexto y el resultado

| Elemento | Comportamiento |
| --- | --- |
| Rutas `web` | Aplican sesión, CSRF y resolución de identidad de sesión. |
| Rutas `api` | Resuelven credenciales bearer mediante el guard seleccionado. El middleware de autenticación exige una identidad cuando el endpoint lo requiere. |
| `public()` | Omite las capas de sesión, CSRF e identidad del contexto. Mantiene las políticas globales y el middleware de aplicación y ruta que corresponda. |
| Parámetros de ruta | Se convierten según el tipo declarado en la URL y se pasan por nombre al manejador. |
| `Request` | Proporciona metadatos, lectores del cuerpo y los archivos temporales de la petición activa. |
| `Schema` de entrada | Recibe el cuerpo procesado y validado antes de invocar la acción. |
| `Response`, `dict` o `msgspec.Struct` | Son retornos admitidos. Un `Schema` devuelto directamente también pasa por validación de salida. |

Los servicios inyectados deben tener sus tipos disponibles en ejecución. Persiste los archivos subidos antes de usarlos en trabajo posterior a la petición. El scope y la capacidad del kernel se liberan al finalizar el flujo, incluido el trabajo asociado a la respuesta.

En `routes/api.py`, deja pública la comprobación de estado y selecciona el guard de token solo para la acción privada. Ambos controladores pertenecen a tu aplicación.

```python
Route.get("/api/status", status).public()
Route.get("/api/me", profile).authGuard("token")
```

## Recorrido recomendado

1. Aprende a declarar métodos, parámetros, grupos y nombres en [Rutas](/es/http/routing).
2. Configura el pipeline y las políticas de acceso en [Middleware HTTP](/es/http/middleware).
3. Organiza acciones e inyección de dependencias en [Controladores](/es/http/controllers).
4. Define los contratos del cuerpo y de la salida en [Validación HTTP](/es/http/validation).
5. Lee formatos, campos repetidos y uploads en [Request y payloads HTTP](/es/http/requests).
6. Construye JSON, vistas, cookies y descargas en [Respuestas](/es/http/responses).
7. Gestiona los estados de error y el diagnóstico en [Excepciones HTTP](/es/http/exceptions).
8. Consulta servicios externos, configura sus destinos y prueba sus respuestas en [Cliente HTTP saliente](/es/http-client/reference).

Para otros flujos y servicios HTTP, consulta [streaming y SSE](/es/realtime/streaming-and-sse), [WebSocket](/es/realtime/websocket) y [páginas y rutas predeterminadas](/es/deployment/health-and-default-responses).

Continúa con [sesiones](/es/sessions), [autenticación](/es/authentication), [schemas](/es/validation), [vistas](/es/views) y [hubs Realtime](/es/realtime).
