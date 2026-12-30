---
title: "Configuración y metadatos"
description: "Distingue la versión de Orionis, la de tu API y la del contrato. Configura .env, info, licencias, rutas y withConfigOpenAPI() en aplicaciones nuevas o existentes."
editUrl: true
lastUpdated: false
---

Una aplicación de Orionis puede publicar la versión `2.4.0` de su API y entregar un contrato OpenAPI `3.1.0`. Comprueba estos valores por separado.

| Pregunta | Fuente | Resultado |
| --- | --- | --- |
| ¿Qué versión del framework está instalada? | `orionis.metadata.VERSION` | Determina las funciones disponibles en el proyecto. |
| ¿Qué versión de mi servicio documenté? | `app.version` | `info.version` en el JSON y la versión que ve el consumidor. |
| ¿Qué formato debe entender mi cliente? | `openapi.spec_version` | El campo raíz `openapi` del contrato. |

## Actualiza un proyecto existente

Comprueba el entorno que usa el proyecto desde su directorio raíz.

```bash
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
```

Mantén tus cambios locales en `config/app.py`. Comprueba que la configuración efectiva lea `APP_NAME` y `APP_VERSION` en los campos `name` y `version`.

Si falta `config/openapi.py`, Orionis incluye valores predeterminados y puede leer las variables de entorno. Para incorporar una copia editable de la plantilla puedes usar `uv run orionis bootstrap:config openapi`. El [comando general de configuración](/es/console/built-in-bootstrap#command-bootstrap-config) recupera archivos que faltan y conserva los existentes. Necesita acceso a GitHub para consultar el catálogo de plantillas. La interfaz y el JSON funcionan sin generar archivos de documentación.

## Elige las URL

Ajusta la llamada existente en `bootstrap/app.py`. `docs` es un argumento por nombre de `withRouting()`.

| Registro | Interfaz integrada | Contrato integrado |
| --- | --- | --- |
| Omitir `docs` o escribir `docs=None` | Desactivada | Desactivado |
| `docs="/docs"` | `GET /docs` | `GET /openapi.json` |
| `docs="/reference"` | `GET /reference` | `GET /openapi.json` |

Usa una ruta estática. El arranque rechaza cadenas vacías, parámetros como `/{tenant}/docs`, consultas, fragmentos y segmentos `.` o `..`. Reserva la ruta elegida y `/openapi.json`. Una ruta GET de la aplicación en cualquiera de esas dos ubicaciones deshabilita el par integrado. La ruta de salud tiene prioridad. Evita también las rutas del sistema como `/favicon.ico` y el prefijo `/_orionis/assets/`.

Si solo quieres activarla en entornos concretos, resuelve el valor de `docs` en el arranque con la configuración de despliegue de tu proyecto. `APP_DEBUG` por sí solo no activa estas URL. Al servir la página en otra ubicación conserva el acceso al contrato en la raíz del mismo origen.

En bootstrap/app.py conserva los archivos de rutas y la URL de documentación en un solo registro. Mantén los demás archivos configurados.

```python
app.withRouting(web="routes/web.py", api="routes/api.py", docs="/docs")
app.create()
```

## Configura el contrato con variables de entorno

La plantilla `config/app.py` define el título y la versión. `config/openapi.py` administra el formato y los metadatos opcionales. En el `.env` de la aplicación actualiza las claves existentes una sola vez y añade las que necesites. Sustituye el contacto y la licencia por los datos que realmente puedas publicar.

```dotenv
APP_NAME="Document API"
APP_VERSION="2.4.0"
OPENAPI_SPEC_VERSION="3.1.0"
OPENAPI_SUMMARY="Document previews and search"
OPENAPI_DESCRIPTION="Preview a document.\nSearch by title."
OPENAPI_TERMS_OF_SERVICE="https://example.org/terms"
OPENAPI_CONTACT_NAME="API Support"
OPENAPI_CONTACT_URL="https://example.org/support"
OPENAPI_CONTACT_EMAIL="support@example.org"
OPENAPI_LICENSE_NAME="MIT"
OPENAPI_LICENSE_IDENTIFIER="MIT"
```

Reinicia los procesos y revisa `GET /openapi.json`. Este extracto muestra los dos campos superiores afectados. El contrato completo también contiene `paths` y puede tener `components`.

```json
{
  "openapi": "3.1.0",
  "info": {
    "title": "Document API",
    "version": "2.4.0",
    "summary": "Document previews and search",
    "description": "Preview a document.\nSearch by title.",
    "termsOfService": "https://example.org/terms",
    "contact": {
      "name": "API Support",
      "url": "https://example.org/support",
      "email": "support@example.org"
    },
    "license": {
      "name": "MIT",
      "identifier": "MIT"
    }
  }
}
```

### Campos y valores predeterminados

| Variable | Destino en el contrato | Valor al omitirla |
| --- | --- | --- |
| `APP_NAME` | `info.title` | `Orionis Application` |
| `APP_VERSION` | `info.version` | `1.0.0` |
| `OPENAPI_SPEC_VERSION` | `openapi` | `3.2.1` |
| `OPENAPI_SUMMARY` | `info.summary` | Se omite |
| `OPENAPI_DESCRIPTION` | `info.description` | Se omite |
| `OPENAPI_TERMS_OF_SERVICE` | `info.termsOfService` | Se omite |
| `OPENAPI_CONTACT_NAME` | `info.contact.name` | Se omite |
| `OPENAPI_CONTACT_URL` | `info.contact.url` | Se omite |
| `OPENAPI_CONTACT_EMAIL` | `info.contact.email` | Se omite |
| `OPENAPI_LICENSE_NAME` | `info.license.name` | Se omite |
| `OPENAPI_LICENSE_IDENTIFIER` | `info.license.identifier` | Se omite |
| `OPENAPI_LICENSE_URL` | `info.license.url` | Se omite |

Los campos opcionales usan `None` por defecto. Elimina o comenta las variables que no uses. Evita cadenas vacías como marcadores.

- Un solo campo de contacto basta. Usa un buzón público único. Si omites los tres campos, desaparece `contact`.
- Los enlaces deben ser URL absolutas HTTP o HTTPS sin credenciales. En Python, `terms_of_service` se publica como `termsOfService`.
- Una licencia necesita `name`. Puedes añadir una expresión SPDX en `identifier` **o** una dirección en `url`. Para publicar condiciones propias, quita `OPENAPI_LICENSE_IDENTIFIER`, define `OPENAPI_LICENSE_NAME` y proporciona `OPENAPI_LICENSE_URL`.
- `info.version` describe la versión para los clientes. Cambiarla conserva las URL, los nombres de operación y la lógica de compatibilidad de tu aplicación.

## Elige 3.1.0 o 3.2.1

La versión predeterminada `3.2.1` representa el método HTTP `QUERY` como la clave `query` de una ruta. Para una herramienta que solo acepta OpenAPI 3.1 configura exactamente `3.1.0`. En ese caso Orionis conserva ese método en la extensión `x-query`. Swagger UI no puede ejecutar la operación desde esa extensión y algunos clientes la ignorarán. Los parámetros de consulta de un GET siguen en `parameters` con `in: query` en ambas versiones.

Prueba el contrato con el generador de clientes o validador que utilice tu equipo. Si cambias de formato, confirma que detecte todos los métodos necesarios. Orionis rechaza otros valores de configuración, incluidos `3.0.3` y `3.1`.

## Configura en Python

Cuando tu proyecto establece valores durante el arranque, llama a `withConfigOpenAPI()` antes de `app.create()`. Conserva el registro de `docs` en `withRouting()`. Este ejemplo fija valores iniciales tipados.

```python
from orionis.foundation.config.openapi import Contact, Info, License

app.withConfigOpenAPI(
    spec_version="3.1.0",
    info=Info(
        summary="Document previews and search",
        contact=Contact(name="API Support", url="https://example.org/support"),
        license=License(name="MIT", identifier="MIT"),
    ),
)
```

Como alternativa, una sola llamada puede recibir un diccionario equivalente.

```python
app.withConfigOpenAPI(
    spec_version="3.1.0",
    info={
        "summary": "Document previews and search",
        "contact": {"name": "API Support", "url": "https://example.org/support"},
        "license": {"name": "MIT", "identifier": "MIT"},
    },
)
```

### Qué valor prevalece

1. Cada llamada a `withConfigOpenAPI()` reemplaza las opciones pendientes de la sección. Agrupa los valores de una misma configuración en una llamada.
2. Al descubrir `config/openapi.py`, sus campos prevalecen. Si define `info`, sustituye el objeto completo, incluidos los campos anidados. La plantilla estándar define `spec_version` e `info`. Para ese caso edita sus variables de entorno o la plantilla.
3. `info.title` e `info.version` proceden de la configuración de la aplicación. No los pases al constructor de `Info`.
4. Si hay una caché de arranque válida, se restauran los valores compilados. Revisa la [invalidación y el despliegue](/es/openapi/testing) si cambiaron los archivos y sigues viendo los datos anteriores.

Continúa con [rutas y operaciones](/es/openapi/operations) para decidir qué contiene `paths`.
