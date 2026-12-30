---
title: "Seguridad y visibilidad"
description: "Decide qué rutas muestra el contrato público, declara Bearer, JWT o cookies y verifica que Swagger UI respete la autenticación, los permisos y CSRF."
editUrl: true
lastUpdated: false
---

Una operación puede aparecer en Swagger UI y exigir un token para ejecutarse. También puede estar oculta y seguir recibiendo peticiones. Decide por separado quién puede consultar la documentación, qué operaciones aparecen en ella y quién puede invocarlas.

## Selecciona la audiencia

Con `docs` habilitado, Orionis selecciona la audiencia a partir de la configuración efectiva del proceso. Para obtener el inventario **interno** se deben cumplir ambas condiciones, `app.env == "development"` y `app.debug is True`. Cualquier otra combinación selecciona el contrato **público**, incluido desarrollo con depuración desactivada. El parámetro `?audience=internal` no permite cambiar la selección.

Los valores predeterminados son `APP_ENV=development` y `APP_DEBUG=True`. En producción define explícitamente `APP_ENV=production` y `APP_DEBUG=False` y comprueba la audiencia antes de permitir el acceso.

| Declaración en una acción HTTP elegible | Interno | Público |
| --- | --- | --- |
| API sin `visibility` | Sí | No |
| Web sin `visibility` | No | No |
| `visibility="internal"` | Sí | No |
| `visibility="public"` | Sí | Sí |
| `visibility="hidden"` | No | No |

La selección ocurre antes de resolver las acciones. El contrato solo arrastra los modelos y esquemas de seguridad alcanzables desde las operaciones seleccionadas. Si una operación pública reutiliza un modelo interno, los campos de ese modelo pueden ser visibles. Diseña modelos de salida específicos y revisa también los tipos anidados.

El contrato público es más estricto. Por ejemplo, una operación que no deja claro si requiere credenciales puede aparecer en el inventario interno y bloquear la publicación pública. Comprueba ambos perfiles con pruebas separadas en un entorno controlado.

En routes/api.py, usa una acción pública de estado solo si no expone información privada. Declara la visibilidad por separado.

```python
Route.get("/status", status).public().document(
    summary="Service availability", visibility="public",
)
```

## Protege una operación visible

Añade este ejemplo a `routes/api.py`. Devuelve el identificador de la ruta y permite comprobar el acceso con un token personal. En una consulta a documentos reales también tendrías que autorizar la lectura del documento solicitado.

```python
from orionis.auth.middleware import AuthenticateTokenMiddleware
from orionis.support.facades import Route


async def document_status(document_id: int) -> dict[str, int]:
    return {"document_id": document_id}


Route.get("/documents/{document_id:int}/status", document_status).authGuard(
    "token"
).middleware(AuthenticateTokenMiddleware).document(
    visibility="public",
    security=({"token": ()},),
    summary="Check document access",
)
```

| Pieza | Responsabilidad |
| --- | --- |
| `.authGuard("token")` | Seleccionar el mecanismo que resuelve la identidad de la ruta API. La resolución admite visitantes. |
| `AuthenticateTokenMiddleware` | Exigir una identidad autenticada con ese mecanismo. |
| `visibility="public"` | Incluir la operación en el contrato público. |
| `security=({"token": ()},)` | Informar al consumidor de la credencial requerida. La coma exterior forma una tupla de una alternativa. |

Con el middleware nativo y sin políticas de error personalizadas, comprueba el rechazo sin credenciales.

```bash
curl -i -H "Accept: application/json" http://127.0.0.1:8000/documents/7/status
```

La respuesta esperada es `401`. El objeto `get` de `/documents/{document_id}/status` contiene este fragmento.

```json
{
  "security": [{"token": []}]
}
```

En `components.securitySchemes.token` verás `type: http` y `scheme: bearer`. El código `401` figura entre las respuestas. Orionis puede deducir el requisito de los middleware nativos de autenticación. Si agregas capas propias, declara el acceso explícitamente y documenta sus respuestas reales, incluidos los errores personalizados.

### Prueba una identidad válida

1. Obtén un [token personal de prueba](/es/authentication/personal-access-tokens) de la aplicación y comprueba su vigencia.
2. Abre `/docs` y selecciona **Authorize**. En `token` introduce solo el valor del token. El esquema Bearer aporta el prefijo.
3. Ejecuta **GET /documents/{document_id}/status** con `7`. Para la función del ejemplo, con identidad válida y acceso permitido, espera `200` y `{"document_id":7}`.
4. Retira la autorización en la interfaz y repite la prueba negativa. Si existen permisos adicionales, prueba también una identidad válida que carezca del permiso requerido.

La interfaz no conserva la autorización Bearer al recargar. Las cookies de sesión siguen su propio ciclo de vida. Evita compartir capturas, comandos generados por la interfaz o registros con cabeceras de autorización.

## Describe el mecanismo activo

| Esquema | Declaración en `.document()` | Uso |
| --- | --- | --- |
| Visitantes | `security=()` | Se publica `security: []`. Confirma que la acción permite acceso anónimo. |
| Token personal | `security=({"token": ()},)` | Bearer HTTP. Usa un token emitido por la aplicación. |
| JWT | `security=({"jwt": ()},)` | Bearer HTTP con `bearerFormat: JWT`. El guard JWT debe estar habilitado. |
| Sesión | `security=({"session": ()},)` | `apiKey` en una cookie cuyo nombre proviene de `session.cookie`. |

Para cambiar la operación del ejemplo a [JWT](/es/authentication/jwt), habilita el guard en la aplicación, usa `.authGuard("jwt")`, importa y aplica `AuthenticateJwtMiddleware` y cambia la declaración a `jwt`. Cambia también el tipo de credencial en las pruebas. Comprueba la configuración de claves y la política de [autorización JWT](/es/authentication/jwt-authorization) fuera del contrato.

En una [sesión web](/es/authentication/session-authentication), inicia sesión en el mismo origen y deja que el navegador maneje la cookie. Las operaciones protegidas por CSRF siguen necesitando el valor que espera la aplicación. Documenta los encabezados y redirecciones reales. Si no puedes reproducir ese flujo desde Swagger UI, usa el cliente de la aplicación en las pruebas de integración.

### Alternativas y requisitos simultáneos

- `security=({"token": ()}, {"jwt": ()})` expresa **token o JWT**. Úsalo solo si la aplicación acepta ambas alternativas en esa operación. La selección de un guard fijo no crea un mecanismo alternativo.
- `security=({"session": (), "token": ()},)` exige **sesión y token** en la misma alternativa. Úsalo únicamente si una política real comprueba ambas credenciales.
- `token` y `jwt` no pueden exigirse juntos en un mismo objeto. Comparten la cabecera `Authorization`. Un requisito nativo obligatorio debe estar presente en cada alternativa.
- Los esquemas nativos utilizan listas de ámbitos vacías. Los permisos, roles, políticas y ámbitos JWT del negocio se aplican en el servidor. Explica esos requisitos en la descripción y prueba sus rechazos. Los controles nativos compatibles pueden aportar `401` y `403`.

`.public()` modifica las capas automáticas del servidor, incluidas las de identidad y, en web, sesión y CSRF. **No la añadas para hacer visible una ruta**. Conserva los middleware y utiliza `visibility`. Una declaración `security=()` que contradice un middleware obligatorio puede invalidar el contrato.

## Protege la página y el JSON

- Si la documentación es privada, aplica la política de acceso de tu aplicación o del proxy a **ambas** URL. Comprueba la respuesta a `GET /openapi.json` sin sesión y con una identidad autorizada. Restringir únicamente el HTML deja el contrato accesible por separado.
- La interfaz utiliza recursos locales, limita las peticiones al mismo origen y desactiva la validación remota. El navegador aún puede restringir ciertos métodos, cabeceras y cookies.
- Las respuestas integradas solicitan `Cache-Control: private, no-store` y `X-Robots-Tag: noindex, nofollow`. Respeta esas directivas en el proxy. Sigue siendo necesaria una política de acceso.
- Usa datos ficticios. El generador puede bloquear credenciales, correos y ejemplos sensibles, incluso dentro de modelos referenciados. Reserva `info.contact.email` para un buzón público validado. Revisa manualmente etiquetas, descripciones, valores permitidos y ejemplos antes de publicar.
- Si el entorno debe quedar sin documentación integrada, omite `docs` y verifica las dos URL. [Pruebas y diagnóstico](/es/openapi/testing) muestra cómo detectar exposición accidental y contratos inválidos.
