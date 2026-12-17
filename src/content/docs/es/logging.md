---
title: "Logs de aplicación"
description: "Registra eventos con Log o ILogger, selecciona un canal y comprende cómo Orionis escribe y conserva sus archivos."
editUrl: true
lastUpdated: false
---

Trabaja dentro de tu **aplicación Orionis existente**, con su entorno, proveedores y bootstrap actuales. Ejecuta los comandos desde su raíz y añade los archivos de ejemplo solo si sus nombres están disponibles. No necesitas otra aplicación ni controlar un loop manualmente.

El sistema de logs permite seguir el comportamiento de una petición, un comando o un job mediante eventos con distintos niveles de severidad. Orionis incluye un servicio `Logger`, el contrato `ILogger` y la fachada `Log`: las tres formas de acceso pertenecen al mismo componente.

El servicio escribe archivos de texto UTF-8 y utiliza un canal activo por proceso. La configuración ofrece seis canales: `stack`, `hourly`, `daily`, `weekly`, `monthly` y `chunked`. **`stack` es un archivo único**, no una agrupación de canales. El componente no requiere instalar un driver adicional.

## Empezar a registrar

Utiliza el logger ya configurado por tu aplicación. No necesitas modificar el entorno para invocarlo. Los valores siguientes son solo una receta opcional para el canal diario:

```dotenv
LOG_CHANNEL=daily
LOG_LEVEL=INFO
LOG_RETENTION=int:7
```

El archivo `config/logging.py` lee estas variables durante la configuración. Lee el entorno al construir la configuración; en los controladores consume el servicio que la aplicación ya preparó. [Canales y configuración](/es/logging/configuration) explica cada variable, los valores predeterminados y la ubicación de los archivos.

Después del arranque de la aplicación, puedes utilizar la fachada desde un controlador:

```python title="app/http/controllers/report_status_controller.py"
"""Exercise logging through the existing application runtime."""

from orionis.http import JSONResponse
from orionis.support.facades import Log


class ReportStatusController:
    """Report the demonstration status and record its access."""

    async def index(self) -> JSONResponse:
        """
        Record the status lookup and return its result.

        Returns
        -------
        JSONResponse
            Complete the operation and return its documented result.
        """
        Log.info("event=report-status-read")
        return JSONResponse({"status": "ready"})
```

En tu archivo de rutas API:

```python title="routes/api.py"
"""Exercise logging through the existing application runtime."""

from app.http.controllers.report_status_controller import ReportStatusController
from orionis.support.facades import Route


Route.get("/reports/status", [ReportStatusController, "index"])
```

Guarda el controlador en `app/http/controllers/report_status_controller.py`. Si la configuración actual selecciona el canal diario y admite INFO, un registro de ejemplo tiene esta forma:

```text
2026-10-23 10:30:00 [INFO]: event=report-status-read
```

Para esa receta diaria opcional, el archivo sigue el patrón `storage/logs/daily_YYYY-MM-DD.log`, relativo a la raíz del proyecto. Si utilizas otro canal, umbral de nivel o ruta personalizada, conserva esos ajustes y consulta su destino real. El provider fija la fachada durante su boot asíncrono; una vez completado ese arranque, `Log.info()` es una llamada **síncrona**, incluso desde un método `async`. No añadas `await`. Para integraciones que acceden antes de ese boot, consulta [el despacho de la fachada](/es/logging/writing-logs#logger-facade).

## Del componente al archivo

```mermaid
flowchart TD
    accTitle: Flujo de un registro de aplicación
    A[config/logging.py: canal, nivel y archivo] --> B[Provider: singleton ILogger y fachada Log]
    B --> C[Controlador, comando, job o servicio]
    C --> D[Log o ILogger: método síncrono]
    D --> E[Inicialización lazy del logger y su handler]
    E --> F{¿El nivel alcanza el umbral efectivo?}
    F -->|Sí| G[Formatear el registro UTF-8]
    F -->|No| H[Filtrar el registro]
    G --> Q{¿Entrega con cola activada?}
    Q -->|Sí| L[Cola limitada e hilo listener]
    Q -->|No| I[Handler: comprobar rotación y retención]
    L --> I
    I --> J[Escribir la línea]
```

En los handlers rotativos, la comprobación sucede antes de escribir la línea; no hay un proceso independiente que rote archivos a una hora fija. El logger estándar del proceso se llama `__orionis__` y no propaga registros al logger raíz de Python.

## Elegir la guía

| Necesidad | Guía |
| --- | --- |
| Seleccionar canal, nivel y directorio | [Canales y configuración](/es/logging/configuration). |
| Usar todos los métodos, inyectar ILogger o registrar una excepción | [Escribir logs](/es/logging/writing-logs). |
| Comprender sufijos, conservación, compresión, cierre y varios workers | [Rotación y ciclo de vida](/es/logging/rotation-and-lifecycle). |

La retención limita **cantidades de archivos**, incluso si el ajuste se llama `retention_days` o `retention_hours`; no elimina un archivo a una antigüedad exacta. El canal `chunked` acumula registros hasta alcanzar `mb_size` y rota antes del siguiente registro. Revisa [el comportamiento de las políticas](/es/logging/rotation-and-lifecycle) antes de elegirlas.

El manejo y la presentación de excepciones se documentan en [Excepciones](/es/exceptions). Esa sección explica cuándo el handler reporta un error; aquí se explica cómo se escribe y conserva ese registro.

## Ejecutar el ejemplo existente

Guarda el controlador y añade el bloque de rutas al archivo API que ya registra tu bootstrap, normalmente `routes/api.py`. Consulta `/reports/status` desde el servidor activo, con su URL base real. Solo si necesitas iniciar el servidor de desarrollo, utiliza `uv run orionis serve`. El contexto API no añade automáticamente `/api`: utiliza `/api/reports/status` únicamente si tu aplicación declara ese prefijo. Conserva sus controles de acceso y las demás rutas; no reemplaces el archivo ni recrees la aplicación.
