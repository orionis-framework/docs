---
title: "Aplicación y contenedor"
description: "Comprende la relación entre el bootstrap, el contenedor, los proveedores y los runtimes HTTP y CLI."
editUrl: true
lastUpdated: false
---

`Application` organiza el arranque y la ejecución de Orionis. Extiende `Container`: **la aplicación también es el contenedor** que registra y construye sus servicios. No necesitas crear un contenedor por separado para cada controlador o comando.

`IApplication` expresa ese contrato e incluye las operaciones de `IContainer`. La instancia se registra durante `create()` y puede recibirse mediante inyección. Los proveedores declaran servicios; el contenedor resuelve dependencias; los kernels HTTP y CLI coordinan cada solicitud o comando.

## Cómo se conectan

```mermaid
flowchart TD
    accTitle: Aplicación y contenedor de Orionis
    A[bootstrap/app.py] --> B[Application: configuración y registros]
    B --> C[Proveedores de servicios]
    C --> D[Contenedor y ciclos de vida]
    B --> E[Entrada HTTP o CLI]
    E --> F[Kernel y scope de ejecución]
    F --> D
    D --> G[Controlador, comando o servicio con dependencias]
```

El bootstrap prepara metadatos. Una caché válida puede restaurarlos desde disco; las instancias de servicios se construyen en la memoria de cada proceso. Un singleton del contenedor no es una instancia compartida entre workers o servidores.

## Recorrido recomendado

| Necesidad | Guía |
|---|---|
| Creación, arranque y cierre | [Ciclo de vida](/es/application/lifecycle) |
| Integración del servidor y protocolos | [ASGI y RSGI](/es/application/server-entrypoints) |
| Inyectar la aplicación y consultar sus servicios | [IApplication y API](/es/application/api) |
| Configurar el archivo de arranque | [Opciones de bootstrap](/es/application/bootstrap) |
| Definir y consultar configuración | [Configuración de aplicación](/es/application/configuration) |
| Rutas físicas y caché por despliegue | [Directorios y caché](/es/application/paths-and-caching) |
| Registrar clases e invocar callables con DI | [Contenedor](/es/application/container) y [registro e invocación](/es/application/container/bindings-and-invocation) |
| Elegir transient, singleton o scoped | [Scopes y concurrencia](/es/application/container/scopes-and-concurrency) |
| Organizar registros e inicialización | [Proveedores](/es/application/container/providers) |
| Exponer un servicio mediante fachada | [Fachadas sync y async](/es/application/container/facades) |

Las variables `.env` se leen exclusivamente en archivos de configuración; su guía independiente es [Entorno](/es/environment). Durante runtime usa los valores resueltos con `app.config()`. Las APIs de Database, Storage, HTTP o Queues se explican en sus secciones; aquí se documenta cómo la aplicación las integra.

## Un ejemplo de inyección

Guarda este controlador en `app/http/controllers/app_info_controller.py`:

```python
from orionis.foundation.contracts.application import IApplication
from orionis.http import JSONResponse


class AppInfoController:
    def __init__(self, app: IApplication) -> None:
        self.app = app

    async def __call__(self) -> JSONResponse:
        return JSONResponse({
            "name": self.app.config("app.name"),
            "created": self.app.isCreated,
        })
```

En el [proyecto Blank de esta edición](/es/getting-started/installation#obtener-un-stack-manualmente), añade este registro en `routes/api.py`. Su bootstrap ya incluye ese archivo en `withRouting(api=...)`.

```python
from app.http.controllers.app_info_controller import AppInfoController
from orionis.support.facades import Route

Route.get("/app-info", AppInfoController)
```

La ruta entrega la clase al contenedor. No construyas otra `Application` dentro del manejador. La [referencia de IApplication](/es/application/api) muestra también inyección por método y límites de configuración compartida.

Desde la raíz del proyecto, ejecuta `uv run --locked python -B reactor serve`. Abre `/app-info` en la URL local que escriba el servidor. Con `APP_NAME=blog`, recibirás HTTP 200 con `{"name":"blog","created":true}`. Detén el servidor con Ctrl+C.
