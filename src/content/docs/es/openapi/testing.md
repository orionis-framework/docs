---
title: "Pruebas, despliegue y diagnóstico"
description: "Comprueba la interfaz, el JSON y las respuestas reales en CI. Diagnostica rutas ausentes, cachés, referencias rotas y errores 503 sin exponer detalles privados."
editUrl: true
lastUpdated: false
---

Un `200` en `/docs` confirma que se entregó el HTML. Para comprobar la integración hace falta también cargar el contrato, encontrar la operación y contrastarla con peticiones reales. Hazlo en un entorno de pruebas que reproduzca los ajustes y las políticas del despliegue.

## Automatiza una comprobación de extremo a extremo

Conserva la ruta de [la primera guía](/es/openapi) y arranca la aplicación desde la raíz del proyecto.

```bash
uv run orionis serve --host 127.0.0.1 --port 8000
```

Guarda este cliente de prueba en `check_openapi.py`. Usa la biblioteca estándar de Python y solo llama al servidor local. Ajusta el origen, la ruta de la interfaz y los nombres si personalizaste el ejemplo. Los estados y la forma de `errors` suponen la política de validación API estándar.

```python
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

base = "http://127.0.0.1:8000"
with urlopen(base + "/docs", timeout=10) as page:
    assert page.headers.get_content_type() == "text/html"
    assert b'id="swagger-ui"' in page.read()

with urlopen(base + "/openapi.json", timeout=15) as response:
    assert response.headers.get_content_type() == "application/json"
    spec = json.load(response)

assert spec["openapi"] in {"3.1.0", "3.2.1"}
op = spec["paths"]["/documents/{document_id}/preview"]["post"]
assert op["operationId"] == "post_documents_preview"
assert op["security"] == []
assert {"200", "422"} <= op["responses"].keys()
assert op["requestBody"]["required"] is True

body = op["requestBody"]["content"]["application/json"]["schema"]
assert body["$ref"] == "#/components/schemas/PreviewInput"
model = spec["components"]["schemas"]["PreviewInput"]
assert {"title", "note"} <= set(model["required"])


def preview(data):
    request = Request(
        base + "/documents/7/preview",
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as result:
            return result.status, json.load(result)
    except HTTPError as error:
        with error:
            return error.code, json.load(error)


status, valid = preview({"title": "  Annual report  ", "note": None})
assert status == 200
assert valid == {"document_id": 7, "heading": "Annual report"}

status, invalid = preview({"title": "Annual report"})
assert status == 422
assert invalid["errors"]["note"][0]["rule"] == "missing"
print("OpenAPI OK", spec["openapi"], spec["info"]["version"])
```

En otra terminal, desde el mismo directorio, ejecuta el cliente con las aserciones habilitadas.

```bash
uv run python check_openapi.py
```

Verás `OpenAPI OK` seguido de la versión del formato y la de tu servicio. Si falla una aserción, compara ese campo con el JSON y con la respuesta del servidor. La comprobación del HTML verifica el punto de montaje. Para probar JavaScript, abre el navegador, comprueba que la pestaña **Red** recibe `/openapi.json` y ejecuta la operación desde Swagger UI.

## Define qué cambios deben detener una entrega

- **Contrato.** En CI, exige la versión concreta que publicas y valida el documento contra el esquema oficial correspondiente de [OpenAPI 3.1](https://spec.openapis.org/oas/3.1/schema-base/2026-11-05) o [OpenAPI 3.2](https://spec.openapis.org/oas/3.2/schema-base/2026-11-12). Usa una herramienta compatible con esa revisión y sus referencias. Fija la revisión del esquema en la validación reproducible del proyecto. El script anterior solo comprueba los campos que utiliza el ejemplo.
- **Compatibilidad.** Compara la última versión aprobada con el contrato público nuevo. Revisa las operaciones eliminadas, cambios de `operationId`, nuevos campos obligatorios, pérdida de nulabilidad, códigos de salida, tipos de contenido o requisitos de seguridad. Una diferencia puede ser válida y aun así exigir una migración del cliente.
- **Privacidad.** Mantén una lista de rutas internas que deban estar ausentes. Comprueba tanto las claves de `paths` como los modelos y ejemplos en `components`. Un modelo compartido seguirá apareciendo si lo necesita una operación pública.
- **Comportamiento.** Prueba al menos una petición válida y una inválida por operación crítica. Para rutas protegidas verifica la identidad ausente, la identidad sin permiso y la identidad autorizada con los resultados reales que defina tu política. Evita escribir credenciales y cuerpos privados en los registros del trabajo.

## Matriz de pruebas

| Escenario | Qué comprobar |
| --- | --- |
| `docs` omitido en una aplicación sin rutas propias en esas URL | `/docs` y `/openapi.json` devuelven `404`. La salud continúa en su ruta configurada. |
| `docs="/reference"` | La interfaz se abre en `/reference` y obtiene el JSON de `/openapi.json`. |
| Desarrollo con depuración activa | Se incluyen las acciones API internas y se excluyen las ocultas. |
| Depuración desactivada o entorno diferente de desarrollo | Solo aparecen las operaciones con `visibility="public"`. |
| Dos operaciones con el mismo identificador explícito dentro de la audiencia | El JSON responde `503` hasta corregir el conflicto. Usa una aplicación de prueba para este caso. |
| Mismo código en dos arranques, con caché fría y restaurada | Compara `paths`, `components`, `info` y `openapi`, incluidas las referencias anidadas. |
| Cliente que depende del método `QUERY` | Revisa `query` en 3.2.1 y `x-query` en 3.1.0. Comprueba qué operaciones muestra realmente el cliente. |

## Diagnostica el problema por síntoma

### La página devuelve 404 o muestra otro contenido

Comprueba el registro efectivo de `withRouting()`, la versión instalada y las rutas GET de la aplicación. Busca una colisión en la URL de la interfaz **o** en `/openapi.json`. Revisa los [nombres reservados](/es/openapi/configuration) y el prefijo que aplica el proxy. Una página propia puede responder `200` en una URL que esperabas que ocupara Orionis.

### El HTML llega pero la pantalla queda vacía

En las herramientas del navegador comprueba el estado y el tipo de contenido de `/openapi.json`, `/_orionis/assets/openapi.js` y los recursos de `/_orionis/assets/swagger-ui/`. Una redirección al inicio de sesión puede devolver HTML donde la interfaz espera JSON. Revisa las políticas de contenido del proxy y sirve los recursos desde el mismo origen.

### El documento tiene paths vacío o faltan rutas

Inspecciona `app.env` y `app.debug` efectivos. Una respuesta `200` con `"paths": {}` es válida si ninguna operación es elegible. Revisa `visibility`, el contexto API o web, el registro de archivos y las [exclusiones](/es/openapi/operations). La consulta `uv run orionis route:list` ayuda a localizar la URL efectiva. Una ruta atendida por el servidor puede quedar fuera del contrato.

### El JSON devuelve 503

Un contrato que falla las comprobaciones se retiene completo. La respuesta genérica `{"message":"API documentation is unavailable."}` evita revelar detalles de la aplicación. Una interfaz disponible y un contrato rechazado pueden coexistir.

1. Reproduce la audiencia que falla en pruebas. Si funciona en desarrollo, revisa primero los requisitos de seguridad y las respuestas de éxito que quedaron ambiguos en las operaciones públicas.
2. Busca `operationId` repetidos y rutas equivalentes como `/files/{id}` y `/files/{name}`. Usa nombres de parámetro coherentes para la misma plantilla entre métodos.
3. Comprueba que modelos y manejadores sean importables. Usa definiciones a nivel de módulo. Verifica que el cuerpo declarado sea compatible con todos los lectores y que sus campos obligatorios coincidan.
4. Revisa el contenido de las respuestas. Una respuesta vacía necesita `content={}`. Comprueba también los errores de políticas propias y las referencias a modelos.
5. Contrasta el guard activo y los middleware con `security`. Revisa si hay JWT desactivado, mecanismos contradictorios o ejemplos y metadatos sensibles.
6. En una copia de prueba reduce las operaciones al último conjunto válido y reincorpora los cambios por grupos para aislar la declaración problemática. Mantén las políticas de acceso. Tras corregirla, reinicia los procesos y repite la prueba pública.

Una configuración inválida, como indicar a la vez `license.identifier` y `license.url`, puede impedir el arranque antes de llegar al endpoint. En ese caso revisa el error de configuración del proceso.

## Despliega y controla la caché

Cada proceso genera el JSON en la primera consulta y reutiliza el resultado para la misma audiencia y metadatos. Las solicitudes iniciales concurrentes al mismo proceso se coordinan. El navegador recibe `private, no-store`. Recargar la pestaña por sí solo no actualiza las rutas compiladas.

Al cambiar rutas, modelos, middleware, configuración o `.env`, actualiza las cachés de arranque y de rutas según tu estrategia de despliegue. Si usas `app.compile(...)`, incluye las fuentes pertinentes en las rutas de invalidación. Reinicia todos los procesos para que capturen los mismos guards y el nombre de la cookie de sesión. Comprueba el resultado desde el origen externo autorizado y desde una sesión sin permisos, incluyendo la URL del JSON.

En un despliegue gradual, dos procesos de versiones distintas pueden contestar de forma diferente. Compara `info.version` y una operación representativa en cada versión antes de retirar los procesos anteriores.

En bootstrap/app.py conserva los archivos de rutas y la URL de documentación en un solo registro. Mantén los demás archivos configurados.

```python
app.compile(invalidation_paths=["routes", "app", "config"])
app.withRouting(web="routes/web.py", api="routes/api.py", docs="/docs")
app.create()
```
