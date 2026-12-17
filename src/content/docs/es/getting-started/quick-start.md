---
title: "Crear y arrancar una aplicación"
description: "Arranca tu aplicación con uv run orionis, comprueba las rutas de cada esqueleto y ejecuta sus primeras pruebas."
editUrl: true
lastUpdated: false
---

<a id="1-instalar-el-proyecto"></a>

## 1. Abrir la aplicación existente

Trabaja en la raíz de la aplicación Orionis que ya utilizas. Su entorno, lockfile, clave, rutas y servicios son el punto de partida. Las consultas de versión y comandos siguientes son diagnósticos opcionales: no instalan ni inicializan el proyecto. La creación de proyectos se explica únicamente en [Instalación](/es/getting-started/installation).

```bash
uv run python --version
uv run python -c "from orionis.metadata import VERSION; print(VERSION)"
uv run orionis list
```

Los comandos se ejecutan desde la raíz de tu aplicación actual. Se requiere Python 3.14 o posterior; el `uv.lock` existente registra las versiones resueltas. No se necesita otra carpeta ni otro entorno virtual.

Usa **`uv run orionis ...`** para los comandos de la aplicación. uv selecciona el entorno del proyecto y el CLI carga `app` desde su `bootstrap/app.py`. Ejecuta los comandos desde esa raíz, donde están `pyproject.toml` y `bootstrap/`.

<a id="2-iniciar-el-servidor-de-desarrollo"></a>

## 2. Utilizar el servicio activo

Continúa mediante el endpoint HTTP, MCP o WebSocket que ya publica tu aplicación. Un proceso gestionado por tu entorno de desarrollo, IDE o despliegue no necesita otro `serve`. El comando siguiente es una referencia operativa solo si la instancia local está detenida y deseas reanudarla.

```bash
uv run orionis serve
```

Cuando se utiliza, `serve` arranca Granian con RSGI por defecto y las opciones del proyecto. El fallback de desarrollo local es `127.0.0.1:8000`, con recarga automática; esa no es la dirección supuesta de tu aplicación activa. Su propietario gestiona el arranque y el cierre.

Si administras ese runtime local detenido, su ayuda describe host, puerto, interfaz y recarga. Los comandos siguientes ilustran esas opciones; no son instancias adicionales que debas lanzar junto al servicio existente.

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

La tabla describe los esqueletos oficiales sin modificar como referencia. Prevalecen las rutas reales de tu aplicación: no recrees una bienvenida, un endpoint de ejemplo ni la preparación de base de datos para seguir esta guía.

| Esqueleto | Primera comprobación |
| --- | --- |
| Master y SSR | El esqueleto sin modificar tiene una bienvenida en `/`; utiliza la página real de tu aplicación y su flujo de identidad existente. |
| Blank | Abre `/up` y añade tus rutas en los archivos registrados bajo `routes/`. Empieza con [enrutamiento HTTP](/es/http/routing). |
| Slim API | Solicita `GET /api/example` para recibir el JSON del controlador de ejemplo. |
| Slim MCP | Comprueba `/up`, ejecuta `uv run orionis mcp:list` y conecta un cliente MCP al endpoint HTTP `/mcp`. Consulta [MCP](/es/mcp). |
| Slim Realtime | Comprueba `/up` y conecta un cliente WebSocket a `/realtime/echo` o `/ws/echo`. Consulta [Realtime](/es/realtime). |
| Slim Worker | Inspecciona la configuración existente de cola/scheduler; más abajo hay una consulta opcional. |

Los clientes opcionales deben apuntar al mismo origen, puerto y ruta del runtime que estás inspeccionando.

:::note[Migraciones y seeders]
Esta guía conserva el esquema y los datos de negocio existentes. Ejecutar migraciones o seeders no es un requisito para inspeccionar una aplicación activa. Cuando una funcionalidad real necesite un cambio de esquema/datos, utiliza el flujo habitual de migraciones de la aplicación y revisa sus efectos; consulta [migraciones y datos iniciales](/es/getting-started/installation#migraciones-y-datos-iniciales).
:::

<a id="arrancar-slim-worker"></a>

### Inspeccionar un worker existente

En una aplicación worker, utiliza su cola configurada, sus tablas existentes y el consumidor activo. Puedes inspeccionar opcionalmente las tareas declaradas sin despachar jobs ni cambiar el almacenamiento:

```bash
uv run orionis schedule:list
```

Despachar un job o iniciar otro consumidor es una acción operativa aparte, no un requisito de esta guía. Utiliza un job inocuo de la aplicación solo cuando quieras ejercitar esa cola y conserva sus políticas de conexión y reintento.

El scheduler o worker activo sigue bajo su gestor de procesos existente. Consulta [colas](/es/queues) y [programación de tareas](/es/console/task-scheduling) cuando necesites modificar o reanudar esos servicios.

## 4. Revisar las rutas y ejecutar las pruebas

Como comprobación opcional, inspecciona el inventario actual de rutas o ejecuta pruebas concretas de la aplicación después de revisar sus fixtures y servicios necesarios.

```bash
uv run orionis route:list
uv run orionis tests
```

El contenido inicial de las pruebas depende del esqueleto. Añade tus casos en `tests/` y comprueba qué servicios o datos requieren antes de ejecutarlos. Si tu aplicación registra un comando propio llamado `tests`, utiliza `uv run orionis test` para seleccionar el runner integrado.

Continúa con [arquitectura y ciclo de vida](/es/getting-started/architecture-and-lifecycle), [configuración](/es/application/configuration) y [escritura y ejecución de pruebas](/es/testing/writing-and-running-tests).
