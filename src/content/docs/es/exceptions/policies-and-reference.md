---
title: "Políticas de errores y referencia"
description: "API de Catch e ICatch, ámbito de resolución, Throwable, reporte, presentación y límites del manejo de excepciones."
editUrl: true
lastUpdated: false
---

## API pública

### Contrato del handler de aplicación

`IBaseExceptionHandler`, disponible en `orionis.failure.contracts.handler`, declara dos métodos async abstractos:

| Método | Retorno | Responsabilidad |
|---|---|---|
| `handleFailure(exception, context)` | `FailureHandling \| None` | Recibir la excepción original y seleccionar efectos diferidos una vez por incidente. |
| `handleResult(value, context)` | `FailureHandling \| None` | Recibir un resultado declarado fallido sin fabricar una excepción. |

Llamar a `handleCLI(exception, console)` o `handleHTTP(exception, request)` con `await` sobre una instancia de `BaseExceptionHandler` emite `DeprecationWarning` en la versión actual. Al extender el handler, usa `handleFailure` para elegir la presentación en cualquiera de los dos transportes.

`BaseExceptionHandler` implementa ambos. Su `handleFailure` retorna un plan que conserva logging y presentación HTTP/CLI predeterminados; su `handleResult` retorna `None`. El helper `toThrowable(exception)` convierte argumentos a texto y conserva el traceback nativo. `isExceptionIgnored(exception)` comprueba la clase exacta en `dont_catch` y rechaza valores que no sean excepciones con `TypeError`.

```python
from orionis.failure.entities import FailureContext


async def test_handler(app):
    handler = await app.getExceptionHandler()
    error = ValueError("Invalid report")
    context = FailureContext(flow="http", expected=True)
    plan = await handler.handleFailure(error, context)
    result = await handler.handleResult(1, FailureContext(flow="cli", expected=True))
    return plan, result


def inspect_error(handler, error):
    details = handler.toThrowable(error)
    return details.classtype, handler.isExceptionIgnored(error)
```

### `FailureHandling`

Se importa desde `orionis.failure.entities`. Es un plan mutable por incidente, separado del contexto y los recibos inmutables.

| Miembro | Significado |
|---|---|
| `logging` | Callback async opcional sin argumentos. El runtime es dueño de su ejecución. |
| `presentation` | Callback async opcional que acepta los argumentos por nombre `flow` y `request=None`. El propietario del protocolo solicita su ejecución. |
| `complete()` | Ejecuta logging una vez; un callback de logging satisfactorio marca `reported=True`. Sin callback permanece en `False`. Las llamadas repetidas no reintentan un callback fallido. |
| `present(*, flow, request=None)` | Ejecuta presentación una vez y conserva su resultado o fallo. |
| `reported`, `degraded` | Estado del manejo del plan. Los recibos del runtime exponen el estado de entrega sin retener el plan ni la excepción. |

El handler selecciona callbacks y retorna el plan. Las protecciones de reporte del runtime rodean su finalización; `complete()` no es un mecanismo independiente de reporte de emergencia. La presentación espera a que el propietario de la ejecución disponga del request vivo. No guardes planes en atributos del singleton ni los conserves entre incidentes independientes.

En una prueba de la política, pasa el plan seleccionado por el manejador. En producción el entorno ejecuta estos pasos.

```python
async def test_presentation(plan, request):
    await plan.complete()
    response = await plan.present(flow="http", request=request)
    return plan.reported, response
```

### Contexto, recibo y throwable

`FailureContext`, `FailureReceipt` y `Throwable` se exportan desde `orionis.failure.entities`.

- `FailureContext` es inmutable y contiene flujo, fase, operación, identificadores de correlación e incidente, `expected`, `reporting_allowed` y metadatos escalares acotados. No retiene objetos de transporte. El runtime deshabilita `reporting_allowed` cuando comienzan a cerrarse los recursos de reporte.
- `FailureReceipt` contiene `event_id`, `delivered`, `reported`, `duplicate` y `degraded`. Entrega no implica logging: los fallos esperados, ignorados o de recepción sin efectos pueden entregarse sin un registro ERROR.
- `Throwable` es una dataclass congelada, keyword-only y slotted, con `classtype`, `message`, `args` y `traceback` nativo opcional. Conserva los valores recibidos sin convertir los elementos de la tupla. `BaseExceptionHandler.toThrowable()` establece `message=str(exception)` y convierte cada argumento a texto. La entidad no se serializa ni formatea por sí sola.

### Catch, fachada y helpers del runtime

`Catch` se exporta desde `orionis.failure`; `ICatch`, desde `orionis.failure.contracts`. Las aplicaciones suelen recibir `ICatch` por inyección o usar `orionis.support.facades.Catch`. `CatchProvider` vincula el servicio singleton y fija la fachada.

`Catch.exception(exception, request=None)` lee `kernel` del scope activo, captura el incidente y solicita presentación HTTP/CLI a su plan. Reutiliza el estado del incidente existente sin otra llamada al hook de aplicación. `Catch.capture(exception, *, context)` no requiere scope ni solicita presentación.

Una llamada explícita a `Catch.exception()` también puede manejar un incidente si la aplicación está creada pero no hay un runtime de fallos activo. Usa un coordinador independiente con el mismo handler y las mismas protecciones de reporte. Requiere un scope activo con `kernel`; no activa observación automática del arranque ni de trabajo externo arbitrario. Las APIs dedicadas a captura siguen devolviendo `None` sin un runtime activo.

`capture`, `capture_result` y `operation` están disponibles en `orionis.failure.runtime`. Capturar requiere un runtime activo después del inicio. Los propietarios notifican fallos explícitamente y conservan sus respuestas, reintentos, recuperación y propagación. Un plan personalizado de resultado puede registrar, pero `capture_result` no reemplaza el resultado original ni renderiza automáticamente.

Cuando la limpieza cruza una frontera de tareas, el propietario puede pasar el
`event_id` del recibo original mediante `capture(..., parent_event_id=...)`.
Así conserva la relación causal del incidente sin modificar la causa ni el
contexto Python de la excepción secundaria.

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

## Configuración y valores predeterminados

No hay archivo de configuración dedicado. Registra la clase del handler mediante `app.withExceptionHandler(...)` antes de `create()`. La política HTTP base lee `app.debug`:

| Valor | Excepción HTTP desconocida |
|---|---|
| `False` | Estado 500 saneado con `Internal Server Error`. |
| `True` | Respuesta detallada con path y método del request. |

El mapeo HTTP recorre el MRO e incluye subclases. Estos son los mensajes públicos del framework, independientes del texto interno de la excepción:

| Excepción | Estado | Mensaje público |
| --- | --- | --- |
| `JwtRequestException` | 400 | `Invalid bearer request` |
| `JwtRefreshException` | 400 | `Invalid refresh token` |
| `JwtAuthenticationException` / `AuthenticationException` | 401 | `Unauthenticated` |
| `AuthorizationException` | 403 | `This action is unauthorized` |
| `RouteNotFound` | 404 | `Route not found` |
| `MethodNotAllowed` | 405 | `Method not allowed` |
| `PayloadTooLargeException` | 413 | `Payload too large` |
| `UnsupportedMediaTypeException` | 415 | `Unsupported media type` |
| `CSRFTokenMismatchException` | 419 | `CSRF token mismatch` |
| `JwtStorageException` | 503 | `Authentication service temporarily unavailable` |

La negociación ordinaria usa `request.wantsJson()`. Los errores JWT conocidos y los errores mapeados bajo el guard `jwt` fuerzan JSON y `Cache-Control: no-store, private`. `JwtRequestException` añade `WWW-Authenticate: Bearer error="invalid_request"`; `JwtAuthenticationException`, `Bearer error="invalid_token"`. Una `AuthenticationException` ordinaria añade `Bearer` cuando el guard actual es `token` o `jwt`. El handler conserva las respuestas específicas y no debe exponer claves, tokens ni detalles internos.


`dont_catch` es un `frozenset` de clases exactas definido en la clase. La coincidencia suprime logging y presentación predeterminados. Las subclases no se ignoran implícitamente. `context.expected=True` suprime logging ERROR predeterminado y conserva presentación. `context.reporting_allowed=False` suprime el uso predeterminado del logger durante el cierre final; los callbacks personalizados de logging deben respetarlo.

```python
def response_format(request):
    return "json" if request.wantsJson() else "html"
```

## Límites de fallos y ciclo de vida

- La ausencia de scope o `kernel` produce `RuntimeError` en `Catch.exception()`; usa captura para recepción sin scope.
- Pasa el request vivo o su adaptador para presentación HTTP. El plan base no produce salida HTTP sin él.
- El runtime protege la ejecución del hook y el logging diferido con comprobaciones de recursión, timeout cooperativo y fallback acotado en stderr. Un fallo del reporte puede degradar la entrega sin impedir la presentación.
- La presentación solicitada por `Catch` usa el mismo timeout cooperativo y protección de reentrada. Si falla o se cancela internamente, se diagnostica una vez en stderr y se propaga el fallo primario sin sustituir su causa. La cancelación real del caller sigue propagándose. No se reintenta una salida que pudo ejecutarse parcialmente; llamadas posteriores reutilizan el fallo del plan.
- La cancelación, `KeyboardInterrupt`, `SystemExit` y `GeneratorExit` no se convierten en fallos de servidor.
- Antes de la activación, capturar retorna `None`. `create()` por sí solo no activa el runtime y los fallos anteriores al inicio exitoso quedan fuera de la garantía.
- El código externo que consume excepciones debe notificarlas explícitamente. Orionis no instala hooks globales de Python para ejecución externa arbitraria.
- El propietario de la ejecución debe declarar explícitamente un resultado fallido; el runtime no infiere fallo de cualquier valor retornado.

Limita estas llamadas a pruebas de compatibilidad de manejadores heredados. Ambas emiten una advertencia de obsolescencia.

```python
async def check_legacy_cli(handler, console):
    await handler.handleCLI(ValueError("Invalid report"), console)


async def check_legacy_http(handler, request):
    return await handler.handleHTTP(ValueError("Invalid report"), request)
```

## Rendimiento y concurrencia

La aplicación reutiliza un handler preparado. El contexto de operación, la deduplicación y los planes aíslan el estado del incidente; las operaciones finalizadas liberan las referencias retenidas. Las operaciones y los intentos de reintento independientes no constituyen un único incidente global. Las dependencias del constructor y la política personalizada deben ser seguras durante la vida compartida del handler.

Los registros de incidentes y sus identificadores se asignan en los caminos de fallo. Los límites de ejecución y las tareas supervisadas aún realizan trabajo de contexto y ciclo de vida en ejecuciones exitosas; no se garantiza costo cero. El logging y la presentación diferidos evitan trabajo de protocolo cuando su propietario no lo solicita.

## Definir un handler personalizado

El contrato de aplicación tiene dos hooks. Implementa ambos al extender directamente `IBaseExceptionHandler` o hereda el comportamiento predeterminado de `BaseExceptionHandler`.

1. Define la política de excepciones a `handleFailure(exception, context)` y la de resultados fallidos a `handleResult(value, context)`.
2. Parte de `plan = await super().handleFailure(exception, context)` para conservar el comportamiento nativo. Retorna ese plan; esperarlo y descartar su retorno pierde los efectos diferidos.
3. Reemplaza logging o presentación asignando callbacks async al plan. Conserva el callback de presentación heredado cuando otros flujos lo necesiten. Usa `context.reporting_allowed` al añadir logging.
4. Mantén el estado de los callbacks local al incidente. Deja que el runtime complete logging y que el propietario del protocolo solicite presentación. No vuelvas a capturar desde ninguno de los hooks.

Las implementaciones directas de `IBaseExceptionHandler` deben implementar ambos métodos abstractos y pueden retornar `None` para recepción sin efectos. El `handleResult` base retorna `None`, por lo que los overrides que deleguen también deben retornar su resultado.

Orionis requiere Python 3.14+ y usa sus servicios HTTP, auth, logging, console y container sin añadir una dependencia externa separada para este módulo.

Conserva un único registro y paso de creación en el arranque existente. Solo un proceso autónomo gestiona su propio inicio y cierre.

```python
from app.exceptions.handler import ExceptionHandler


def configure_handler(app):
    app.withExceptionHandler(ExceptionHandler)
    return app.create()
```

## Estructura del módulo

| Ruta | Responsabilidad |
|---|---|
| `catch.py` | Captura y despacho de presentación usando el plan del incidente. |
| `runtime.py` | Activación posinicio, finalización protegida, captura, supervisión y deduplicación. |
| `entities/context.py` | Contexto inmutable y recibo de entrega. |
| `entities/handling.py` | Logging diferido y presentación conservada para un incidente. |
| `base/handler.py` | Política predeterminada seleccionada por los dos hooks de aplicación. |
| `entities/throwable.py` | Registro estructurado de excepción con traceback nativo. |
| `enums/kernel_type.py` | Marcadores de scope `CONSOLE` y `HTTP`. |
| `contracts/` | Interfaces de Catch y del handler con dos hooks. |
| `provider.py` | Binding singleton y fijación de fachada. |

## Helpers y recibos de observación

| API | Comportamiento |
| --- | --- |
| `with operation(app, flow="runtime", operation=None, correlation_id=None, isolated=False)` | Abre o comparte contexto; no captura. `isolated=True` separa el ledger del intento. |
| `await capture(error, expected=False, phase="execution", ...)` | Entrega la excepción original y devuelve `FailureReceipt` o `None`. Admite `parent_event_id` para una causa observada al transferir limpieza entre tareas. |
| `await capture_result(value, expected=True, phase="result", ...)` | Declara fallido un valor sin traceback artificial; no lo sustituye. Cada llamada puede producir otra observación. |
| `capture_nowait(error, expected=False, phase="execution", ...)` | Programa observación desde un callback; devuelve future de asyncio, future thread-safe o `None`. |

Los tres helpers aceptan `app=`, `runtime=`, `flow`, `operation`, `correlation_id` y `metadata`; un runtime explícito tiene prioridad. Los valores predeterminados de flujo, nombre y correlación pueden heredarse de la operación compatible. `capture_result` no admite `parent_event_id`. Usa [la introducción](/es/exceptions#observar-un-fallo-en-tu-aplicación) y [el callback](/es/exceptions/contexts-and-transports#observación-explícita-en-headless) como módulos ejecutables en la aplicación actual.

La deduplicación está ligada al objeto excepción y al ledger vivo, no a su mensaje. Operaciones independientes o intentos con `isolated=True` pueden volver a observar la misma instancia. Un recibo `duplicate=True` puede referirse a una entrega aún en progreso; espera la captura propietaria si necesitas su estado final. `delivered=True` no implica `reported=True`, y `degraded=True` identifica degradación o fallback. No guardes el recibo como reemplazo de una respuesta o decisión de reintento.

`FailureContext` conserva hasta 32 entradas de metadatos, con claves string de hasta 128 caracteres y valores string truncados a 1024. Admite `str`, `int`, `float`, `bool` y `None`; descarta objetos vivos. Las claves que contienen `password`, `secret`, `token`, `authorization` o `cookie` se redactan sin distinguir mayúsculas. Ese filtro no detecta secretos incrustados en otros valores: envía únicamente identificadores y datos diagnósticos seguros. Incluye `parent_event_id` para relacionar un incidente causal sin cambiar la cadena Python de excepciones.

El timeout cooperativo predeterminado es de 5 segundos por acción protegida (hook, logging o presentación). No interrumpe código síncrono que bloquea el loop. El runtime no convierte cancelación o señales de proceso en errores HTTP normales.

En un callback síncrono, conserva el futuro devuelto y espéralo en su bucle propietario antes de cerrar.

```python
import asyncio
from concurrent.futures import Future
from orionis.failure.runtime import capture, capture_nowait, capture_result, operation


async def read_status(app, read):
    with operation(app, flow="runtime", operation="read-status"):
        try:
            result = await read()
        except ValueError as error:
            await capture(error, app=app, expected=True)
            return None
        if result == "failed":
            await capture_result(result, app=app)
        return result


def report_from_callback(app, error):
    return capture_nowait(error, app=app, expected=True)


async def finish_reporting(pending):
    if pending is None:
        return None
    if isinstance(pending, Future):
        return await asyncio.wrap_future(pending)
    return await pending
```
