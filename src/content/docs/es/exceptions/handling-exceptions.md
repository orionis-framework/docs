---
title: "Reportar y gestionar excepciones"
description: "Personaliza el handler global, separa reporte y presentación, conserva la inyección de dependencias y gestiona fallos desde HTTP, consola y servicios."
editUrl: true
lastUpdated: false
---

## Puntos de entrada de la aplicación

Los controladores y servicios ordinarios utilizan el handler ya registrado, como muestra [el ejemplo de servicio](/es/exceptions#exceptions-service). Observar un fallo no requiere cambiar su registro. La personalización siguiente es opcional, solo cuando quieras modificar la política de fallos. Usa el handler registrado por el bootstrap de tu aplicación existente. El ejemplo siguiente **extiende** `app.exceptions.handler.ExceptionHandler`, conservando su política actual. Si utilizas otra ruta, importa esa clase. Guarda primero el módulo completo de la siguiente sección como `app/exceptions/failure_docs_handler.py`; después cambia únicamente el import y la llamada de registro existentes en `bootstrap/app.py`, antes de su `app.create()`:

En ese archivo, importa `FailureDocsHandler` desde `app.exceptions.failure_docs_handler` y sustituye la llamada existente por `app.withExceptionHandler(FailureDocsHandler)`.

No añadas una segunda aplicación ni una segunda llamada de registro. Integra cualquier override que ya tengas: no reemplaces reglas de negocio por el ejemplo. La clase original puede heredar de `BaseExceptionHandler`, que implementa los dos hooks; si implementas `IBaseExceptionHandler` directamente, debes proporcionar ambos.

La aplicación prepara y reutiliza un handler fuera de scopes de request. Sus dependencias de constructor deben tener una vida compatible. `handleFailure(exception, context)` y `handleResult(value, context)` deben retornar el plan seleccionado o `None`. Awaitar el método heredado y descartar su retorno elimina sus efectos. No vuelvas a capturar desde el hook ni guardes excepciones o planes en atributos del singleton.

Conserva un único registro y paso de creación en el arranque existente. Solo un proceso autónomo gestiona su propio inicio y cierre.

```python
from app.exceptions.handler import ExceptionHandler


def configure_handler(app):
    app.withExceptionHandler(ExceptionHandler)
    return app.create()


async def inspect_in_host(app):
    await app.boot()
    try:
        handler = await app.getExceptionHandler()
        return type(handler).__name__
    finally:
        await app.aclose()
```

## Un incidente, un plan diferido

1. Un límite de ejecución entrega la excepción original y su `FailureContext` inmutable al runtime.
2. El runtime deduplica la propagación dentro de la operación e invoca `handleFailure` una vez para ese incidente.
3. `BaseExceptionHandler` construye un plan `FailureHandling` sin registrar ni renderizar. El runtime llama a su `complete()` bajo las protecciones de recursión, timeout y fallback.
4. Cuando un propietario HTTP o CLI necesita salida, `Catch.exception()` usa `present(flow=..., request=...)` del mismo plan. No vuelve a invocar un hook de aplicación. Los demás propietarios conservan su recuperación, respuesta de protocolo o propagación.

El plan pertenece al incidente, no al handler compartido. `complete()` ejecuta una vez su callback asíncrono opcional `logging()`. `present()` ejecuta una vez su callback asíncrono opcional `presentation(*, flow, request=None)` y conserva el resultado. Si un callback falla, se conserva ese fallo y las llamadas repetidas no lo reintentan. No ejecutes estos métodos dentro del hook de aplicación.

El logging predeterminado resuelve `ILogger` y escribe un registro de excepción usando `Throwable` y el traceback original. `context.expected=True` omite ese logging. Las clases exactas en `dont_catch` omiten logging y presentación, aunque el hook recibe la excepción original. Durante el cierre final, `context.reporting_allowed=False` también impide que el plan base programe logging; la política personalizada debe respetar ese indicador.

`handleResult` recibe un resultado declarado fallido sin construir una excepción ni un traceback. Su implementación base retorna `None`. Una implementación personalizada puede retornar un plan para logging diferido; capturar ese resultado no reemplaza el valor original ni presenta automáticamente una respuesta HTTP/CLI.

## Personalizar una respuesta HTTP

Este módulo añade una excepción de dominio y los dos hooks en una única clase. Para `OrderConflictError`, reemplaza solo la presentación HTTP por un mensaje público 409; conserva el logging y la presentación heredada de otros flujos. El callback anterior se guarda antes de reemplazarlo: llamar al propio `plan.present()` desde ese callback provocaría recursión.

```python title="app/exceptions/failure_docs_handler.py"
"""Extend existing application policy with a domain response and result logging."""

from orionis.failure.entities import FailureContext, FailureHandling
from orionis.http import JSONResponse
from orionis.support.facades import Log
from app.exceptions.handler import ExceptionHandler as ApplicationExceptionHandler


class OrderConflictError(Exception):
    """Represent an order that has already been processed."""


class FailureDocsHandler(ApplicationExceptionHandler):
    """Preserve application policy while handling an order conflict."""

    async def handleFailure(
        self, exception: BaseException, context: FailureContext,
    ) -> FailureHandling | None:
        """
        Select an HTTP conflict response without replacing other presentation.

        Parameters
        ----------
        exception : BaseException
            Original incident supplied by the execution owner.
        context : FailureContext
            Immutable metadata controlling reporting policy.

        Returns
        -------
        FailureHandling | None
            Inherited plan with incident-local conflict presentation when needed.
        """
        plan = await super().handleFailure(exception, context)
        if (
            plan is None
            or not isinstance(exception, OrderConflictError)
            or self.isExceptionIgnored(exception)
        ):
            return plan
        inherited_presentation = plan.presentation

        async def present(*, flow: str, request: object | None = None) -> object:
            """
            Render the public conflict message for HTTP callers.

            Parameters
            ----------
            flow : str
                Presentation flow requested by the protocol owner.
            request : object | None, optional
                Live request forwarded to inherited presentation when needed.

            Returns
            -------
            object
                Conflict response, inherited output or no presentation.
            """
            if flow == "http":
                return JSONResponse(
                    {"message": "Order already processed"}, status_code=409,
                )
            if inherited_presentation is not None:
                return await inherited_presentation(flow=flow, request=request)
            return None

        plan.presentation = present
        return plan

    async def handleResult(
        self, value: object, context: FailureContext,
    ) -> FailureHandling | None:
        """
        Select logging for declared nonzero console results.

        Parameters
        ----------
        value : object
            Original outcome declared failed by its execution owner.
        context : FailureContext
            Origin and reporting permissions for the outcome.

        Returns
        -------
        FailureHandling | None
            Deferred logging plan, or the application's inherited result policy.
        """
        if (
            context.flow != "console"
            or not isinstance(value, int)
            or value == 0
            or not context.reporting_allowed
        ):
            return await super().handleResult(value, context)

        async def record() -> None:
            """
            Record the command's declared failed value.

            Returns
            -------
            None
                Send the numeric outcome to the application's logger.
            """
            Log.error(f"Command {context.operation} returned exit code {value}")

        return FailureHandling(logging=record)
```

No añadas `OrderConflictError` a `dont_catch` si necesitas la respuesta 409: esa política suprime logging y presentación. Para suprimir solo logging, establece `plan.logging = None` antes de retornar el plan. El runtime ejecuta logging después del hook; el propietario del transporte solicita la presentación. Las funciones anidadas conservan estado local por incidente.

<a id="failed-results"></a>

## Observar resultados fallidos de comandos

El `handleResult` del mismo módulo recibe los códigos no cero que Reactor declara fallidos con `context.flow == "console"`. La presentación de excepciones CLI utiliza por separado `flow="cli"`; no confundas ambos valores.

El callback `record()` se selecciona para un entero no cero con `reporting_allowed=True`. Reactor utiliza el valor predeterminado `expected=True` de `capture_result`: esta política elige registrar explícitamente esos resultados también. Si necesitas omitir los resultados esperados, añade la condición `context.expected` y conserva el resultado heredado; en ese caso los códigos no cero del dispatcher no producirán este log. La captura no fabrica una excepción ni modifica el código de salida. La política base de resultados devuelve `None`; el ejemplo añade un ERROR diferido. Otros resultados delegan a la política heredada. Mantén ambos overrides en la misma clase.



## Política HTTP y CLI predeterminada

`Catch.exception()` lee `kernel` en el scope activo: `KernelContext.CONSOLE` pide presentación `flow="cli"`, y `KernelContext.HTTP` pide `flow="http"` con el request o adapter vivo. Otros valores no presentan. Si no existe scope o `kernel`, lanza `RuntimeError`. Los kernels ya realizan ese trabajo; no añadas una segunda llamada a `Catch` en todos los controllers.

El handler base mapea errores conocidos por su MRO, incluso subclases. Los errores desconocidos retornan un 500 genérico con debug desactivado. Los errores JWT conocidos incluyen sus códigos 400/401/503, desafíos Bearer, JSON y cabeceras de caché específicas; consulta la [tabla completa](/es/exceptions/policies-and-reference#configuración-y-valores-predeterminados).

Para verificar la política sin modificar el handler activo ni enviar peticiones de red, añade este módulo de pruebas. Invoca los hooks y efectos deliberadamente como **prueba unitaria de la política**; no es un ejemplo de cómo reportar emergencias en producción. El mock evita escribir el log de la aplicación:

```python title="tests/operations_docs/test_failure_policy.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify failure policy within the existing application's native test runner."""

import json
from unittest.mock import patch
from orionis.failure.entities import FailureContext
from orionis.foundation.contracts.application import IApplication
from orionis.http import JSONResponse
from orionis.support.facades import Log
from orionis.test import TestCase
from app.exceptions.failure_docs_handler import FailureDocsHandler, OrderConflictError


class TestFailurePolicy(TestCase):
    """Verify domain presentation and deferred reporting without external effects."""

    async def testDomainResponse(self, app: IApplication) -> None:
        """
        Check a public conflict response without exposing the internal message.

        Parameters
        ----------
        app : IApplication
            Existing application providing handler dependencies.

        Returns
        -------
        None
            Complete the response and reporting assertions.
        """
        handler = await app.make(FailureDocsHandler)
        plan = await handler.handleFailure(
            OrderConflictError("Internal sample detail"),
            FailureContext(flow="http", expected=True),
        )
        self.assertIsNotNone(plan)
        self.assertIsNone(plan.logging)
        response = await plan.present(flow="http")
        self.assertIsInstance(response, JSONResponse)
        self.assertEqual(response.getStatusCode(), 409)
        self.assertEqual(
            json.loads(response.getBody()), {"message": "Order already processed"},
        )

    async def testResultLogging(self, app: IApplication) -> None:
        """
        Execute the deferred logger once and preserve the failed value.

        Parameters
        ----------
        app : IApplication
            Existing application providing handler dependencies.

        Returns
        -------
        None
            Assert one logger call without writing application logs.
        """
        handler = await app.make(FailureDocsHandler)
        plan = await handler.handleResult(
            2, FailureContext(flow="console", operation="sample", expected=True),
        )
        self.assertIsNotNone(plan)
        self.assertFalse(plan.reported)
        with patch.object(Log, "error") as error:
            await plan.complete()
            await plan.complete()
            error.assert_called_once_with("Command sample returned exit code 2")
        self.assertTrue(plan.reported)

    async def testReportingPermission(self, app: IApplication) -> None:
        """
        Retain inherited result policy when reporting is unavailable.

        Parameters
        ----------
        app : IApplication
            Existing application providing handler dependencies.

        Returns
        -------
        None
            Assert that no new logging action was selected.
        """
        handler = await app.make(FailureDocsHandler)
        plan = await handler.handleResult(
            2, FailureContext(flow="console", reporting_allowed=False),
        )
        self.assertIsNone(plan)

    def testSafeMetadata(self) -> None:
        """
        Bound diagnostic values and redact credential-like metadata keys.

        Returns
        -------
        None
            Assert safe scalar retention and redaction.
        """
        context = FailureContext(metadata={
            "job_id": 7,
            "authorization": "demonstration-value",
            "request": object(),
            "detail": "x" * 1100,
        })
        self.assertEqual(context.metadata["job_id"], 7)
        self.assertEqual(context.metadata["authorization"], "[REDACTED]")
        self.assertNotIn("request", context.metadata)
        self.assertEqual(len(context.metadata["detail"]), 1024)
```

```shell
uv run orionis tests --start-dir tests/operations_docs/test_failure_policy.py --verbosity 1 --no-panel
```

Debe ejecutar cuatro casos aprobados. `tests` es el alias nativo salvo que tu aplicación registre un comando propio con ese nombre; en ese caso utiliza `uv run orionis test` con las mismas opciones. La prueba valida presentación y contratos de efectos, no un servidor HTTP ni el envío por ASGI/RSGI.

Un fallo de logging no impide por sí mismo presentar. El runtime contiene errores de hooks y logging, utiliza diagnósticos acotados en stderr y conserva la excepción principal ante errores secundarios. La cancelación y las señales de control conservan su comportamiento.

## Captura despues del inicio

El CLI y HTTP activan observación después de terminar correctamente su startup; HTTP sin lifespan usa inicialización perezosa. `create()` solo no activa esa garantía. El comando completo de [la introducción](/es/exceptions#observar-un-fallo-en-tu-aplicación) utiliza la aplicación y el runtime que ya arrancó el dispatcher: no necesita llamadas manuales a `boot()` ni `aclose()`.

Un host headless externo tiene un contrato de propiedad distinto: `IApplication.boot()` adquiere su propietario y `IApplication.aclose()` lo libera, cancela y drena trabajo supervisado cuando termina el último propietario y cierra recursos de logging. No ejecuta callbacks HTTP. Si integras un host propio, sigue [ciclo de vida](/es/application/lifecycle); no copies ese manejo dentro de controllers, comandos ni métodos de prueba nativos.

Para recibir un recibo sin presentación, también puedes inyectar `ICatch` y esperar `catch.capture(error, context=FailureContext(...))`. No requiere un scope; sí un runtime activo. Un recibo distingue entrega, reporte, duplicación y degradación. `None` significa que no hay runtime activo o que la excepción es una señal de control excluida. Para callbacks síncronos, usa el [ejemplo completo de callback](/es/exceptions/contexts-and-transports#observación-explícita-en-headless).

Conserva consumo de streams y tareas supervisadas dentro de la operación que los posee. `Loop.createTask` permite supervisión; tareas externas creadas directamente con `asyncio.create_task` necesitan su propio propietario y limpieza. Ningún hook global de Python observa por sí solo ejecución externa arbitraria.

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
