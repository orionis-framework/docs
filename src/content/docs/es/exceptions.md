---
title: "Gestión de excepciones"
description: "Observa fallos desde servicios y controladores existentes y personaliza su reporte o presentación solo cuando la política lo requiera."
editUrl: true
lastUpdated: false
---

## Descripción general

Los límites de ejecución del framework entregan las excepciones a un handler de aplicación después del inicio exitoso. `handleFailure(exception, context)` recibe la excepción original una vez por incidente y retorna un plan `FailureHandling` o `None`. `handleResult(value, context)` recibe resultados declarados fallidos sin fabricar excepciones; su implementación predeterminada retorna `None`.

`BaseExceptionHandler` prepara logging y presentación diferidos. El runtime completa el logging bajo sus protecciones de reporte; `Catch.exception()` solicita la presentación HTTP o CLI del mismo plan sin volver a llamar al handler. La política predeterminada conserva `Throwable`, el traceback nativo en el log, el mapeo de estados HTTP, respuestas 500 seguras en producción, detalle en debug y salida CLI.

Los fallos anteriores al inicio quedan fuera de esta cobertura. El código externo que consume errores necesita un propietario explícito que notifique al runtime. La recepción permanece disponible durante el cierre; cuando empiezan a cerrarse los recursos de reporte, `context.reporting_allowed` pasa a false y el plan base deja de programar llamadas al logger.

```python
from orionis.failure.entities import FailureContext


async def test_handler(app):
    handler = await app.getExceptionHandler()
    error = ValueError("Invalid report")
    context = FailureContext(flow="http", expected=True)
    plan = await handler.handleFailure(error, context)
    result = await handler.handleResult(1, FailureContext(flow="cli", expected=True))
    return plan, result
```

## Requisitos

- Python 3.14 o posterior. La observación automática requiere un runtime Orionis iniciado correctamente; el manejo explícito con `Catch.exception()` necesita una aplicación creada y el scope indicado abajo.
- Scope activo con `kernel` para `Catch.exception()`; `capture()` no requiere scope.
- Request o adaptador de transporte para presentación HTTP.
- Servicios de aplicación para logging, salida de consola y respuestas predeterminadas.
- Handlers personalizados que implementen el contrato de dos hooks; los overrides deben retornar el plan heredado para conservar sus efectos.

Personaliza `handleFailure` para excepciones y `handleResult` para resultados declarados fallidos. Devuelve el plan seleccionado para que el runtime complete sus efectos.

## Recorrido del módulo

- [Gestionar excepciones](/es/exceptions/handling-exceptions)
- [Políticas de errores y referencia](/es/exceptions/policies-and-reference)
- [Captura después del inicio](/es/exceptions/handling-exceptions#captura-despues-del-inicio)
- [Definir un handler personalizado](/es/exceptions/policies-and-reference#definir-un-handler-personalizado)

Continúa por: [http](/es/http) · [logging](/es/logging).

## Configuración compilada y procesos activos

Registra `app.withExceptionHandler(ExceptionHandler)` antes de `create()`. Con la configuración bloqueada, un cambio ordinario de registro lanza `RuntimeError`. Con configuración compilada, la selección procede de metadatos bootstrap cacheados; llamar al método de registro no reemplaza esa selección.

La aplicación cachea tanto la clase como la instancia compartida del handler. Reinicia los procesos después de modificar su registro o código. Mantén `app` y `bootstrap` en las rutas de invalidación. Si debes reconstruir los artefactos de optimización, `uv run orionis optimize:clear` elimina cachés compiladas y artefactos de build del proyecto; no configura el handler por sí mismo.

Conserva un único registro y paso de creación en el arranque existente. Solo un proceso autónomo gestiona su propio inicio y cierre.

```python
from app.exceptions.handler import ExceptionHandler


def configure_handler(app):
    app.withExceptionHandler(ExceptionHandler)
    return app.create()
```

## Observar un fallo en tu aplicación

Trabaja desde la raíz de tu **aplicación Orionis existente**, con sus dependencias, configuración, bootstrap y handler actuales. No crees otra aplicación ni cambies el entorno para ejecutar estos ejemplos. El runtime HTTP o CLI existente se encarga del inicio y el cierre.

Usa la primera función para un fallo recuperado. La segunda corresponde únicamente al responsable de un ámbito HTTP activo que necesita una respuesta.

```python
from orionis.failure.entities import FailureContext
from orionis.support.facades import Catch


async def observe_retry(error):
    context = FailureContext(flow="runtime", expected=True)
    receipt = await Catch.capture(error, context=context)
    return receipt is not None and receipt.delivered


async def render_http_error(error, request):
    return await Catch.exception(error, request=request)
```

<a id="exceptions-service"></a>

### Recuperar un fallo esperado desde un servicio

Guarda estos módulos con nombres disponibles. El servicio es propietario de un campo de importación rechazado, observa el error esperado de conversión y devuelve `None` como decisión de recuperación. Usa el handler actual; no cambia el handler ni el bootstrap:

```python title="app/services/import_quantity_service.py"
"""Recover an expected invalid row through the existing failure runtime."""

from orionis.failure.runtime import capture


class ImportQuantityService:
    """Convert a trusted import field while retaining recovery ownership."""

    async def parse(self, raw: str) -> int | None:
        """Parse an integer or report its expected conversion failure.

        Parameters
        ----------
        raw : str
            Text field already selected from an application import.

        Returns
        -------
        int | None
            Parsed quantity, or absence when conversion is rejected.
        """
        try:
            return int(raw)
        except ValueError as error:
            await capture(error, expected=True, metadata={"field": "quantity"})
            return None
```

```python title="app/http/controllers/import_quantity_controller.py"
"""Preview an import conversion within the existing HTTP runtime."""

from app.services.import_quantity_service import ImportQuantityService
from orionis.http import JSONResponse


class ImportQuantityController:
    """Demonstrate a service-owned recovery without replacing the handler."""

    async def preview(self, service: ImportQuantityService) -> JSONResponse:
        """Return a rejected fixture without exposing its exception details.

        Parameters
        ----------
        service : ImportQuantityService
            Import service supplied by the active request container.

        Returns
        -------
        JSONResponse
            Explicit validation response with HTTP status 422.
        """
        quantity = await service.parse("invalid-row")
        return JSONResponse({"accepted": quantity is not None}, status_code=422)
```

Añade la acción de preview al archivo API ya registrado, conservando su política de acceso:

```python title="routes/api.py"
"""Register the import preview action in the current route file."""

from app.http.controllers.import_quantity_controller import ImportQuantityController
from orionis.support.facades import Route

Route.get("/imports/quantity-preview", [ImportQuantityController, "preview"])
```

Consulta la acción con tu servidor, URL y prefijo de rutas actuales. El fixture determinista devuelve HTTP 422 con `{"accepted": false}`. En una importación real, pasa el campo seleccionado por tu flujo de validación/importación; no devuelvas excepciones en crudo ni objetos de petición sin validar. `expected=True` suprime el reporte ERROR predeterminado; un handler personalizado puede seleccionar otros efectos. El retorno del servicio y el estado del controlador son decisiones explícitas de recuperación: `capture()` no las elige.

Deja que los fallos inesperados se propaguen hasta el límite HTTP o CLI nativo. Si el servicio observa un error inesperado y debe propagarlo, utiliza `raise` sin argumentos dentro de `except`; no lo consumas solo para obtener un recibo. Solo necesitas personalizar el handler cuando cambies la política, como explica [gestión de excepciones](/es/exceptions/handling-exceptions).

### Opcional: inspeccionar recibos y deduplicación mediante un comando

Guarda este módulo en el directorio de comandos que ya utiliza la aplicación, normalmente `app/console/commands`. Si el nombre existe, elige otro y conserva el archivo anterior:

```python title="app/console/commands/failure_observation_command.py"
"""Observe handled failures within the application's existing CLI lifecycle."""

import json
from orionis.console.base import BaseCommand
from orionis.failure.runtime import capture, capture_result, operation
from orionis.foundation.contracts.application import IApplication


class FailureObservationCommand(BaseCommand):
    """Check exception observation, deduplication and declared failed results."""

    signature: str = "docs:failure-observe"
    description: str = "Observe a handled validation failure and a failed value."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """
        Observe failures without replacing their owner's recovery decision.

        Parameters
        ----------
        app : IApplication
            Existing application started by the native command dispatcher.

        Returns
        -------
        int
            Return zero after receiving the three expected receipts.
        """
        with operation(app, flow="worker", operation="sample-row", isolated=True):
            try:
                int("invalid-row")
            except ValueError as error:
                first = await capture(error, expected=True, metadata={"row": 1})
                duplicate = await capture(error, expected=True)
            result = await capture_result({"accepted": False}, metadata={"row": 1})
        if first is None or duplicate is None or result is None:
            self.error("Failure observation is not active.")
            return 1
        self.writeLine(json.dumps({
            "delivered": first.delivered,
            "reported": first.reported,
            "duplicate": duplicate.duplicate,
            "same_event": first.event_id == duplicate.event_id,
            "result_delivered": result.delivered,
        }))
        return 0
```

```shell
uv run orionis docs:failure-observe
```

Con la política predeterminada, debe mostrar `delivered: true`, `reported: false`, `duplicate: true`, `same_event: true` y `result_delivered: true`. El primer recibo confirma la entrega al handler, no la escritura de un log. `expected=True` suprime el ERROR predeterminado; `capture_result` usa `expected=True` por defecto. Una política personalizada puede seleccionar otros efectos.

La segunda captura reutiliza el incidente porque recibe **el mismo objeto excepción dentro de la misma operación**. El resultado fallido se declara explícitamente: el runtime no interpreta todos los diccionarios o valores de retorno como fallos. El comando demuestra una recuperación y elige retornar `0`; capturar no modifica automáticamente el código de salida, una respuesta HTTP ni las decisiones de reintento.

`operation` es un context manager síncrono que añade contexto y deduplicación; no captura automáticamente. Cuando el propietario necesita propagar, llama a `capture(error)` y utiliza `raise` sin argumentos dentro del `except`. Sigue [personalización](/es/exceptions/handling-exceptions) para definir efectos y [contextos y transportes](/es/exceptions/contexts-and-transports) para conservar la propiedad de cada flujo.
