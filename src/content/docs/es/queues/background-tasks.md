---
title: "Tareas después de la respuesta"
description: "Asocia callbacks breves del mismo proceso a respuestas HTTP de una aplicación Orionis existente; usa colas persistentes para trabajo durable."
editUrl: true
lastUpdated: false
---

`BackgroundTask` difiere un callable dentro del proceso que atiende la solicitud. El adaptador HTTP lo espera después de completar su paso de envío. Esto no confirma que el cliente haya recibido la respuesta. El trabajo puede perderse al terminar el proceso, ante una cancelación o un fallo de envío. Usa [queues con un backend persistente](/es/queues) cuando necesites persistencia y reintentos.

## Devolver una respuesta con una acción breve posterior

Usa tu **aplicación existente**, con Python 3.14 o posterior y su versión instalada de Orionis. Sigue los [prerrequisitos de aplicación y CLI](/es/queues#queues-demo); este ejemplo no necesita conexión de queues, worker ni configuración nueva.

Guarda este controlador completo en `app/http/controllers/background_ack_demo_controller.py`:

```python
"""Accept a synthetic receipt and log its deferred follow-up."""

from orionis.background import BackgroundTask
from orionis.http import JSONResponse
from orionis.http.base import BaseController
from orionis.support.facades import Log


def record_background_ack(*, receipt_id: int) -> None:
    """Record the synthetic receipt in the application log.

    Parameters
    ----------
    receipt_id : int
        Identifier accepted by the demonstration endpoint.

    Returns
    -------
    None
        Write the follow-up log entry.
    """
    Log.info(f"background-ack-demo receipt={receipt_id}")


class BackgroundAckDemoController(BaseController):
    """Accept the fixed receipt through the existing HTTP application."""

    async def store(self) -> JSONResponse:
        """Attach a short follow-up to the accepted response.

        Returns
        -------
        JSONResponse
            Return status 202 with a pending background callback.
        """
        return JSONResponse(
            {"receipt_id": 42, "accepted": True},
            status_code=202,
            background=BackgroundTask(record_background_ack, receipt_id=42),
        )
```

Añade este registro al archivo de rutas API **que tu bootstrap ya carga**, normalmente `routes/api.py`, conservando sus rutas actuales:

```python
from app.http.controllers.background_ack_demo_controller import BackgroundAckDemoController
from orionis.support.facades import Route


Route.post("/api/docs/background-ack", [BackgroundAckDemoController, "store"])
```

Usa el servidor de la aplicación que ya está en ejecución y el archivo de rutas que carga. Si tu despliegue cachea metadatos de rutas, sigue su procedimiento habitual de actualización al añadir esta acción. Las peticiones opcionales siguientes ilustran un origen local: usa el origen y la autenticación de tu aplicación actual.

En otra terminal:

```shell
curl -i -X POST http://127.0.0.1:8000/api/docs/background-ack
```

Espera estado `202`, JSON `{"receipt_id":42,"accepted":true}` y una entrada `background-ack-demo receipt=42` en la salida de logging configurada por la aplicación. Construir el callback no escribe esa entrada; lo invoca el adaptador. La tarea recibe el callable y su argumento nombrado explícito, sin inyección del contenedor en el callback.

El adaptador sigue atendiendo la solicitud mientras espera el callback. Un fallo no puede modificar un estado ya enviado. La [guía de ejecución completa](/es/queues/background-tasks/response-tasks) añade marcadores locales observables, servicios inyectados, colecciones ordenadas, un comando nativo y comprobaciones de errores.

## Recorrido

1. [Ejecutar acciones después de responder](/es/queues/background-tasks/response-tasks): preparación de la aplicación existente, ejemplos completos HTTP y CLI, tiempos del transporte, cancelación y API pública.

`BackgroundTask` no tiene claves de configuración, proveedor, broker, persistencia ni política de reintentos propios. La ejecución manual corresponde a un punto de entrada de una aplicación iniciada, como `BaseCommand.handle()` async con el logger habitual disponible.

Relacionados: [http](/es/http) · [queues](/es/queues) · [logging](/es/logging)

Un trabajo de cola sin dependencias inyectadas se puede probar aparte de la tarea de respuesta.

```python
from orionis.queues import BaseJob


async def test_handler(job: BaseJob):
    await job.handle()
```
