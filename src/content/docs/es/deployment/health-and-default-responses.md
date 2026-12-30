---
title: "Salud, errores y rutas predeterminadas"
description: "El router registra favicon, robots.txt, sitemap.xml y la ruta de salud configurada por la aplicación. DefaultResponses renderiza páginas mediante IViewEngine, sirve un conjunto…"
editUrl: true
lastUpdated: false
---

Trabaja dentro de tu **aplicación existente**, con su bootstrap, rutas y servicios configurados. El router registra GET para `/favicon.ico`, `/robots.txt`, `/sitemap.xml` y la ruta de salud. `DefaultResponses` renderiza HTML mediante `IViewEngine`, construye JSON y sirve una lista cerrada de recursos del paquete; no publica cualquier archivo del proyecto.

## Comprobar disponibilidad

Comprueba el proceso por la ruta declarada en `app.withRouting(health="/up")`, desde otra consola:

```shell
uv run orionis serve --interface asgi --host 127.0.0.1 --port 8000 --no-reload
```

```shell
curl -i -H "Accept: application/json" http://127.0.0.1:8000/up
```

El estado normal devuelve `200` y `{"message":"Online Application"}`. Durante mantenimiento devuelve `503` y `{"message":"Application in Maintenance"}`. Ambas respuestas añaden `Cache-Control: no-cache, no-store, must-revalidate`. Sin una preferencia JSON, renderiza la página HTML correspondiente. En Windows utiliza `curl.exe`; si restringiste `ALLOWED_HOSTS`, añade el `Host` público esperado.

La ruta devuelve el estado de mantenimiento de Orionis; **no comprueba automáticamente base de datos, cola, correo ni otros servicios**. Añade un endpoint de disponibilidad propio cuando el balanceador necesite validar dependencias, con sus timeouts y política de acceso. El proceso debe haber iniciado el flujo HTTP para responder, pero un `200` no verifica todos los componentes diferidos.

Puedes cambiar el path en el registro de bootstrap existente. `None` o una cadena vacía conservan el fallback `/up`; no deshabilitan la ruta. No sustituyas tu bootstrap por otro ejemplo para cambiar este valor.

Para una ventana de mantenimiento, desde la misma raíz y con la misma configuración:

```shell
uv run orionis down
uv run orionis up
```

Son operaciones alternativas: ejecuta `down` al iniciar la ventana y `up` al finalizarla, no consecutivamente como preparación normal. Escriben el marcador `app.path("storage_framework") / "maintenance"`. Los workers que comparten ese directorio lo consultan con una caché de hasta 100 ms; no necesitan reiniciar para observarlo. Un marcador ilegible activa mantenimiento y una marca ausente/no reconocida vuelve a la configuración. No cierran conexiones ni cancelan trabajo ya iniciado. La ruta de salud sigue accesible y refleja el estado; los demás endpoints pasan por la política de mantenimiento.

Conserva los archivos de rutas en la llamada de arranque existente. El ejemplo supone que el proyecto tiene un archivo de rutas de API.

```python
def register_health(app):
    app.withRouting(api="routes/api.py", health="/up")
    return app


def maintenance_marker(app):
    return app.path("storage_framework") / "maintenance"
```

## Presentar errores desde un servicio

Añade este controlador en un archivo nuevo de tu aplicación:

```python title="app/http/controllers/deployment_pages_controller.py"
"""Present an application-owned service-unavailable response."""

from orionis.http import HTMLResponse, JSONResponse
from orionis.http.default.responses import DefaultResponses


class DeploymentPagesController:
    """Present a public error without exposing internal diagnostics."""

    async def unavailable(self, pages: DefaultResponses) -> HTMLResponse | JSONResponse:
        """
        Return a temporary service-unavailable response.

        Parameters
        ----------
        pages : DefaultResponses
            Concrete response service resolved by the existing application.

        Returns
        -------
        HTMLResponse | JSONResponse
            JSON response with a retry interval and a noncacheable policy.
        """
        return await pages.error(
            503,
            {"message": "Catalog temporarily unavailable"},
            expects_json=True,
            headers={"Retry-After": "30"},
        )
```

Usa la clase concreta `DefaultResponses`, que el contenedor puede construir. **`IDefaultResponses` no está registrado automáticamente**; si prefieres ese contrato, declara su binding explícito en el proveedor existente. No des por hecho que la instancia construida para tu controlador sea el objeto interno que utiliza el kernel.

Añade esta ruta al archivo API que ya registra tu bootstrap, conservando sus imports y rutas actuales:

```python title="routes/api.py"
"""Register the temporary public-error demonstration route."""

from orionis.support.facades import Route
from app.http.controllers.deployment_pages_controller import DeploymentPagesController

Route.get(
    "/_deployment/unavailable",
    [DeploymentPagesController, "unavailable"],
).public()
```

```shell
curl -i http://127.0.0.1:8000/_deployment/unavailable
```

Debe devolver `503`, el mensaje público, `Retry-After: 30` y una política `Cache-Control` no almacenable. `.public()` evita las capas de sesión/CSRF/identidad del perfil, pero conserva las políticas globales y el middleware explícito. Es una demostración de respuesta de error, no un endpoint de salud para el balanceador. Retira esta ruta cuando termine la comprobación.

`error(status_code, content, *, expects_json, headers=None)` acepta un estado entero/`HTTPStatus` entre 100 y 599. Un texto JSON se convierte en `{"message": texto}`; un diccionario conserva sus campos. HTML escapa la descripción. Una política `Cache-Control` explícita prevalece; si falta, se añade la política general sin caché. No incluyas secretos ni tracebacks en un mensaje público.

Guarda este módulo para validar los contratos sin iniciar otra aplicación ni otro loop:

```python title="tests/deployment_docs/test_default_pages.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Check default responses through the existing application container."""

import json
from orionis.foundation.contracts.application import IApplication
from orionis.http.default.responses import DefaultResponses
from orionis.test import TestCase
from app.http.controllers.deployment_pages_controller import DeploymentPagesController


class TestDefaultPages(TestCase):
    """Check public errors without starting another application."""

    async def testUnavailable(self, app: IApplication) -> None:
        """
        Resolve the controller and validate its response contract.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native test runner.

        Returns
        -------
        None
            Complete status, payload and header assertions.
        """
        controller = await app.make(DeploymentPagesController)
        response = await app.call(controller, "unavailable")
        self.assertEqual(response.getStatusCode(), 503)
        self.assertEqual(json.loads(response.getBody()), {
            "message": "Catalog temporarily unavailable",
        })
        self.assertEqual(response.getHeader("retry-after"), ["30"])
        self.assertIn("no-store", ",".join(response.getHeader("cache-control") or []))

    async def testExplicitCachePolicy(self, pages: DefaultResponses) -> None:
        """
        Preserve an explicitly supplied response cache policy.

        Parameters
        ----------
        pages : DefaultResponses
            Concrete service resolved through application dependency injection.

        Returns
        -------
        None
            Complete the header assertion.
        """
        response = await pages.error(
            404,
            "Missing",
            expects_json=True,
            headers={"Cache-Control": "private, max-age=10"},
        )
        self.assertEqual(response.getHeader("cache-control"), ["private, max-age=10"])

    def testAssetAllowlist(self, pages: DefaultResponses) -> None:
        """
        Reject an arbitrary path outside the packaged asset allowlist.

        Parameters
        ----------
        pages : DefaultResponses
            Concrete service resolved through application dependency injection.

        Returns
        -------
        None
            Complete the missing-resource assertion.
        """
        response = pages.asset("../../../.env")
        self.assertEqual(response.getStatusCode(), 404)
```

```shell
uv run orionis tests --start-dir tests/deployment_docs/test_default_pages.py --no-panel --verbosity 1
```

Debe registrar **tres casos aprobados**. El CLI usa la aplicación y resuelve el controlador/servicio; esta prueba no abre un socket HTTP. Si tu proyecto registra su propio comando `tests`, utiliza `uv run orionis test` con los mismos argumentos. Consulta [Pruebas](/es/testing).

## Personalizar autenticación opcional

Los formularios de autenticación son una funcionalidad opcional de la aplicación y no un requisito para publicar HTTP. Si la aplicación los utiliza, conserva su `Route.auth()` en el archivo web ya registrado. No lo añadas una segunda vez durante el despliegue.

El perfil web aporta sesión y CSRF. Login, registro y recuperación utilizan middleware para invitados; logout exige identidad de sesión y la verificación admite el enlace desde un navegador autenticado. El registro resuelve el modelo configurado en `auth.identity.model`; no está fijado a `app.models.user.User`. Los controladores predeterminados necesitan también vistas, hashing, correo, tablas y política de verificación compatibles. Sigue [identidad y sesión](/es/authentication/session-authentication) y [recuperación de cuentas](/es/authentication/account-recovery) para una integración completa, no una declaración aislada de rutas.

Conserva un único registro de autenticación en el archivo de rutas web existente.

```python
from orionis.support.facades import Route

Route.auth()
```

## Cachés y cambios de archivos

| Ruta | Candidato de la aplicación | Fallback |
| --- | --- | --- |
| `/favicon.ico` | `favicon.ico`, `favicon.png`, `favicon.svg`, en ese orden. | Favicon del paquete. |
| `/robots.txt` | `robots.txt`. | Archivo del paquete. |
| `/sitemap.xml` | `sitemap.xml`. | HTML 404; no se genera un mapa de rutas de negocio. |

Estos candidatos se buscan en `app.path("storage_app_public")`, normalmente `storage/app/public`, mediante el servicio de directorios. Esa ruta no cambia automáticamente al modificar el disco `public` de `config/filesystems.py`: mantén ambas configuraciones coherentes si personalizas el almacenamiento. Declarar GET de favicon, robots o sitemap en las rutas de aplicación reemplaza sus handlers predeterminados.

El servicio conserva el path elegido mientras exista. Cambiar su contenido se observa en lecturas posteriores; eliminarlo provoca una nueva selección. Al añadir un candidato de mayor prioridad, reinicia los workers para que lo seleccionen. El montaje `/static` es responsabilidad de Granian y es distinto de estos handlers y de `/_orionis/assets/`, que solo admite archivos internos de una lista cerrada. Un archivo publicado por Granian no atraviesa el middleware de las rutas.

El HTML de salud se almacena por estado en la instancia y se invalida al cambiar nombre, locale o zona horaria de la aplicación. Las páginas de error y excepción se renderizan por petición. `exception()` puede incluir traceback, contexto y un enlace de asistencia que codifica diagnósticos: no es una frontera de autorización. Mantén `APP_DEBUG=bool:false` y una [política de excepciones](/es/exceptions) adecuada en producción.

En una prueba local, pasa el generador de respuestas predeterminadas configurado. Mantén los diagnósticos en privado.

```python
async def inspect_local_error(responses):
    response = await responses.exception("/reports", "GET", ValueError("Example"))
    return response.getStatusCode()
```
