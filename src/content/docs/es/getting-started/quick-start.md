---
title: "Crear y arrancar una aplicación"
description: "Crea una ruta JSON con su controlador y servicio, y comprueba el resultado dentro de tu aplicación Orionis."
editUrl: true
lastUpdated: false
---

<a id="1-instalar-el-proyecto"></a>

## 1. Abrir la aplicación existente

Abre la carpeta de tu aplicación, donde se encuentran `pyproject.toml` y `bootstrap/app.py`. Vas a añadir `GET /api/quotes/3`, calcular el precio de tres artículos y comprobar el resultado. El ejemplo utiliza **Slim API** y funciona también en aplicaciones que registran `routes/api.py`. Si necesitas crear el proyecto, sigue primero la guía de [Instalación](/es/getting-started/installation).

```bash
uv run python --version
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
uv run orionis list
```

Ejecuta `uv run orionis` desde este directorio. uv selecciona el entorno del proyecto y el framework carga `app` desde `bootstrap/app.py`. Comprueba que `app.withRouting(...)` incluye `api="routes/api.py"`. Si tu aplicación se dedica a procesar trabajos, servir MCP o gestionar WebSockets, puedes omitir el ejemplo HTTP y consultar las comprobaciones de tu plantilla más abajo.

<a id="2-iniciar-el-servidor-de-desarrollo"></a>

## 2. Utilizar el servicio activo

Si ya tienes el servicio HTTP activo, utiliza su URL. Si está detenido, arráncalo desde la raíz del proyecto y deja abierta esta terminal. Para [Inertia](/es/getting-started/installation#inertia-starter), prepara el cliente y añade `--hot`.

```bash
uv run orionis serve
```

En desarrollo, `serve` utiliza Granian con RSGI y recarga automática por defecto. Visita `http://127.0.0.1:8000/up` o la dirección que muestra la terminal. Si el puerto está ocupado, detén el servidor con Ctrl+C y elige otro.

```bash
uv run orionis serve --help
uv run orionis serve --host 127.0.0.1 --port 8080
```

Las opciones `--interface asgi` y `--no-reload` se añaden al mismo comando. `serve` utiliza la configuración de la aplicación para determinar el entorno de ejecución. Consulta [despliegue](/es/deployment) antes de preparar un servicio de producción.

:::note[Compatibilidad con reactor]
Los esqueletos conservan el lanzador `reactor`. `uv run python reactor serve` delega en el mismo CLI del framework. El comando recomendado para el trabajo diario es `uv run orionis serve`.
:::

## 3. Acceder a la aplicación

Utiliza el origen actual de la aplicación y su ruta de salud configurada, a menudo `/up`. Esa ruta devuelve `200` durante el funcionamiento normal y `503` en mantenimiento. No verifica la base de datos ni otros servicios externos; para ellos utiliza las comprobaciones propias de la aplicación.

Estas comprobaciones corresponden a las plantillas originales. Si has modificado tu aplicación, consulta las rutas reales en los archivos registrados mediante `withRouting()`.

| Esqueleto | Primera comprobación |
| --- | --- |
| Master y SSR | Abre `/` y prepara las tablas de autenticación antes de utilizar cuentas. |
| Inertia | Abre `/` con Vite activo y prueba `/sign-up` después de preparar las tablas. |
| Blank | Abre `/up` y añade tus rutas en los archivos registrados bajo `routes/`. Empieza con [enrutamiento HTTP](/es/http/routing). |
| Slim API | Solicita `GET /api/example` para recibir el JSON del controlador de ejemplo. |
| Slim MCP | Comprueba `/up`, ejecuta `uv run orionis mcp:list` y conecta un cliente MCP al endpoint HTTP `/mcp`. Consulta [MCP](/es/mcp). |
| Slim Realtime | Comprueba `/up` y conecta un cliente WebSocket a `/realtime/echo` o `/ws/echo`. Consulta [Realtime](/es/realtime). |
| Slim Worker | Inspecciona la configuración existente de cola/scheduler; más abajo hay una consulta opcional. |

:::note[Migraciones y seeders]
El endpoint de cotizaciones del ejemplo y la ruta de salud funcionan sin base de datos. Si vas a probar las cuentas u otras funciones con persistencia, consulta [Migraciones y datos iniciales](/es/getting-started/installation#migraciones-y-datos-iniciales).
:::

<a id="arrancar-slim-worker"></a>

### Inspeccionar un worker existente

En un proyecto de tipo worker, consulta las tareas programadas sin enviar trabajos ni iniciar un segundo consumidor.

```bash
uv run orionis schedule:list
```

Consulta [colas](/es/queues) y [programación de tareas](/es/console/task-scheduling) para ejecutar los servicios en segundo plano.

## 4. Crear un endpoint de cotizaciones

Conserva las rutas y los controladores existentes. El ejemplo utiliza un precio fijo de 250 centavos por artículo. Puedes probarlo sin base de datos, migraciones ni credenciales.

### Escribe el servicio

Crea `app/services/price_service.py` y, si hace falta, el directorio `services`. El servicio permite calcular el precio de forma independiente del protocolo HTTP.

```python
class PriceService:
    """Calculate the total in integer cents."""

    def total(self, quantity: int) -> int:
        """Charge 250 cents per item."""
        return quantity * 250
```

### Escribe el controlador

Crea `app/http/controllers/quote_controller.py`. Orionis obtiene `quantity` de la URL y resuelve el servicio concreto `PriceService` gracias a la anotación de tipo de `prices`.

```python
from orionis.http import JSONResponse, response
from orionis.http.base import BaseController

from app.services.price_service import PriceService


class QuoteController(BaseController):
    """Return a quote without saving an order."""

    async def show(self, quantity: int, prices: PriceService) -> JSONResponse:
        """Calculate the requested quantity at the current unit price."""
        return response.json({
            "quantity": quantity,
            "total_cents": prices.total(quantity),
        })
```

### Registra la ruta

En `routes/api.py`, añade al principio las importaciones que falten y coloca la llamada a `Route.get` **fuera** de los grupos existentes. La ruta ya incluye `/api`. El conversor `int` entrega un entero a la acción.

```python
from orionis.support.facades import Route

from app.http.controllers.quote_controller import QuoteController

Route.get("/api/quotes/{quantity:int}", [QuoteController, "show"]).name("quotes.show")
```

Conserva los archivos de rutas en la llamada de arranque existente. El ejemplo supone que el proyecto tiene un archivo de rutas de API.

```python
def register_health(app):
    app.withRouting(api="routes/api.py", health="/up")
    return app
```

### Comprueba el resultado

Espera a que el servidor se recargue. Abre `http://127.0.0.1:8000/api/quotes/3` en el navegador y ajusta el origen al de tu servidor. Recibirás HTTP `200` con este cuerpo JSON.

```json
{"quantity": 3, "total_cents": 750}
```

Prueba `/api/quotes/4`. El total debe cambiar a `1000`. Si recibes `404`, revisa `uv run orionis route:list` en otra terminal, comprueba que el prefijo `/api` aparece una sola vez y reinicia el proceso local si desactivaste la recarga automática.

### Prueba el cálculo

Guarda el caso en `tests/test_price.py`. El ejecutor inyecta el mismo servicio en el método de prueba. Puedes ejecutar la prueba con el servidor HTTP detenido.

```python
from orionis.test import TestCase

from app.services.price_service import PriceService


class TestPrice(TestCase):
    """Exercise pricing through the application container."""

    def testThreeItems(self, prices: PriceService) -> None:
        """Verify the total for three items."""
        self.assertEqual(prices.total(3), 750)
```

<a id="4-revisar-las-rutas-y-ejecutar-las-pruebas"></a>

## 5. Revisar las rutas y ejecutar las pruebas

Ejecuta estos comandos desde la raíz del proyecto. Busca `quotes.show` en el listado de rutas y comprueba que `testThreeItems` supere la prueba.

```bash
uv run orionis route:list
uv run orionis tests
```

El contenido inicial de las pruebas depende del esqueleto. Añade tus casos en `tests/` y comprueba qué servicios o datos requieren antes de ejecutarlos. Si tu aplicación registra un comando propio llamado `tests`, utiliza `uv run orionis test` para seleccionar el runner integrado.

Continúa con [arquitectura y ciclo de vida](/es/getting-started/architecture-and-lifecycle), [configuración](/es/application/configuration) y [escritura y ejecución de pruebas](/es/testing/writing-and-running-tests).
