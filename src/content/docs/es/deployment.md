---
title: "Preparar un despliegue"
description: "Prepara Orionis para producción y elige Windows Server, Linux o Docker con supervisión, HTTPS y proxy inverso."
editUrl: true
lastUpdated: false
---

Publica el **proyecto completo de tu aplicación**: código, `bootstrap/`, `config/`, `routes/`, `resources/`, `database/`, `pyproject.toml` y `uv.lock`, además de los artefactos de frontend que utilice. Instalar únicamente el paquete del framework no publica tu aplicación.

**¿Vas a desplegar páginas Inertia?** Distribuye juntos los recursos públicos y el manifiesto privado. Sigue la [lista de despliegue](/es/deployment/docker#inertia-release), configura el [SSR opcional](/es/inertia/rendering) y supervisa el [proceso de renderizado](/es/console/built-in-application) por separado del servicio HTTP.

Las guías parten de una aplicación instalada y probada. Sustituye el dominio de ejemplo `app.example.com`, las rutas y las credenciales por los de tu entorno.

| Escenario | Proceso de aplicación | Proxy y HTTPS |
| --- | --- | --- |
| [Windows Server](/es/deployment/windows-server) | Servicio Windows mediante WinSW | Caddy como servicio independiente |
| [Linux](/es/deployment/linux) | Servicio systemd sin privilegios | Nginx con certificado TLS |
| [Docker](/es/deployment/docker) | Contenedor sin privilegios | Caddy y red privada de Compose |

## Arquitectura de publicación

```mermaid
flowchart TD
    accTitle: Publicación de una aplicación Orionis
    B["Cliente"] -->|"HTTPS / WSS :443"| P["Proxy inverso"]
    P -->|"HTTP / WebSocket privado :8000"| G["Granian · ASGI · un worker"]
    G --> A["bootstrap.app:app"]
    A --> K["Kernel HTTP · rutas · middleware"]
    K --> S["Servicios y almacenamiento"]
    Q["Worker de colas / scheduler"] --> S
    M["Supervisor del sistema o Docker"] --> G
    M --> Q
```

Granian ya forma parte de las dependencias de Orionis. El objeto `app` creado en `bootstrap/app.py` implementa **ASGI** y **RSGI**. Estas guías seleccionan ASGI explícitamente, con su ciclo de inicio y cierre habilitado, y un worker como punto de partida. Consulta [Aplicación y Contenedor](/es/application) para personalizar el bootstrap.

## Preparar dependencias y configuración

Los ejemplos utilizan Python **3.14**. Comprueba `requires-python`, `.python-version` y el lockfile de tu aplicación antes de elegir otra versión. Resuelve y prueba las dependencias y extras necesarios en desarrollo; distribuye el `uv.lock` resultante. Desde la raíz del proyecto en el servidor:

```shell
uv sync --locked --no-default-groups --python 3.14
```

`--locked` exige que el lockfile corresponda al proyecto; si falla, corrígelo antes de publicar. `--no-default-groups` excluye los grupos predeterminados, incluido `dev`; las dependencias de producción deben estar declaradas fuera de esos grupos. Los servicios ejecutarán después el Python de `.venv` directamente, sin resolver paquetes en cada arranque. [Referencia de uv](https://docs.astral.sh/uv/reference/cli/#uv-sync).

Proporciona el `.env` privado **antes de importar la aplicación o ejecutar `uv run orionis`**. Fija el directorio de trabajo del servicio en la raíz del proyecto: el componente de entorno toma esa ubicación para leer el archivo. Sus valores se consumen desde `config/`. Consulta [Entorno](/es/environment).

```dotenv
APP_ENV=production
APP_DEBUG=bool:false
ALLOWED_HOSTS=list:["app.example.com"]
TRUSTED_PROXIES=list:["127.0.0.1"]
SESSION_DRIVER=file
SESSION_SECURE=bool:true
```

Conserva las demás variables, especialmente **la `APP_KEY` existente** y las conexiones. Este fragmento supone un proxy en el mismo servidor y sesiones de archivo en una instancia; Docker usa otra IP de proxy. Configurar sesiones no las añade a las rutas API.

Si esta instalación existente no tiene clave, `uv run --no-sync orionis key:generate` crea una y la guarda en `.env`; sin `--force` conserva una existente. Provisiona la clave una sola vez y reutilízala en todos los procesos de la misma aplicación. No la regeneres por despliegue: los datos previamente cifrados dependen de ella.

Utiliza `uv run orionis ...` desde la raíz de la aplicación. Después de una sincronización bloqueada, añade `--no-sync` para ejecutar las operaciones sin volver a resolver dependencias:

```shell
uv run --no-sync orionis about
uv run --no-sync orionis route:list
uv run --no-sync orionis serve --interface asgi --export
```

Ejecuta las comprobaciones con la identidad y el directorio del servicio. `serve --export` muestra el comando resuelto y termina sin iniciar el servidor.

## Servidor y archivos públicos

```shell
uv run --no-sync orionis serve --interface asgi --host 127.0.0.1 --port 8000 --no-reload --log
```

`serve` admite `--interface` (`rsgi` por defecto o `asgi`), `--host`, `--port`, `--log`, `--no-reload` y `--export`. Las opciones explícitas prevalecen sobre `APP_HOST` y `APP_PORT`, que a su vez tienen prioridad sobre `app.host` y `app.port` si tu configuración los define. Reserva [`--hot` y `--vite-port`](/es/console/built-in-application#command-serve) para desarrollo local. Sin esos valores, usa el puerto 8000 y loopback en desarrollo o `0.0.0.0` en producción. Fija `--host 127.0.0.1` detrás de un proxy local y `--no-reload` para desactivar recarga también fuera de producción. El launcher mantiene un supervisor y un worker administrado; no reemplaza el proceso CLI en Unix. `--workers` y las opciones avanzadas del servidor pertenecen a Granian.

| Decisión | `serve` | Servicios de estas guías |
| --- | --- | --- |
| Dirección | `--host` → `APP_HOST` → `app.host` opcional → fallback según entorno | Loopback en Windows/Linux; red privada en Docker |
| Workers | Uno en desarrollo o Windows; CPU en Unix en producción | Uno explícito |
| Recarga | Fuera de producción, salvo `--no-reload` | Deshabilitada explícitamente |
| Archivos públicos | Lee el disco `public` | Montaje equivalente configurado en Granian |

Las guías llaman a `python -B -m granian` para fijar esas decisiones. El destino es `bootstrap.app:app`, sin `--factory`. Para RSGI puedes seleccionar `--interface rsgi` con el mismo objeto. No uses `wsgi` ni `asginl`: el primero no corresponde al contrato de Orionis y el segundo omite el lifespan ASGI. [Interfaces de Granian](https://github.com/emmett-framework/granian).

El disco público predeterminado es `storage/app/public`, publicado como `/static`. Si cambias `PUBLIC_PATH` o `PUBLIC_URL`, actualiza también los argumentos de montaje del servidor directo. Granian atiende ese montaje antes del kernel: los archivos públicos no pasan por los middleware de Orionis. Nunca publiques la raíz del proyecto ni `storage/app/private`.

## Permisos, cachés y datos persistentes

El proceso necesita leer el código y escribir en los directorios que use: bootstrap, logs, vistas compiladas, sesiones, temporales y archivos de aplicación. Las guías conceden escritura en `storage/`. SQLite necesita además escritura en el **directorio** de su archivo para crear archivos auxiliares; configura esa ruta y sus permisos. Consulta [drivers de base de datos](/es/database/drivers).

`app.compile(...)` habilita la persistencia de configuración, comandos y rutas conforme se preparan durante el arranque, habitualmente en `storage/framework/bootstrap`. La caché contiene configuración resuelta, rutas absolutas y posiblemente secretos. Protégela como el `.env`; no la copies desde desarrollo ni entre versiones con diferentes rutas de código.

La invalidación comprueba las rutas declaradas en el bootstrap. Cambiar solo variables del proceso no garantiza invalidar una caché existente. Con la versión detenida, elimina su caché de bootstrap o ejecuta `uv run --no-sync orionis optimize:clear` conociendo su alcance: también limpia bytecode y directorios Python `build`/`dist`. Reinicia después todos los procesos persistentes. Consulta la [configuración de aplicación](/es/application/configuration).

Conserva fuera de releases desechables los archivos subidos, bases SQLite, sesiones y colas persistentes que necesites. Docker utiliza volúmenes. Un directorio local no se comparte automáticamente entre servidores.

```python
def configure_cache(app):
    app.compile(
        path="storage/framework/bootstrap",
        invalidation_paths=["config", "routes", "app"],
    )
    return app.compiledPath
```

## Datos y procesos auxiliares

Respalda y revisa las migraciones antes de aplicarlas. Ejecútalas una vez por despliegue, con la configuración de producción:

```shell
uv run --no-sync orionis migrate:status
uv run --no-sync orionis migrate
```

Si la aplicación utiliza auth, ejecuta también `uv run --no-sync orionis auth:migrate` antes de iniciar tráfico o seeders que dependan de sus tablas. Prepara roles, permisos, sus relaciones, tokens personales y recuperación de contraseñas en la conexión predeterminada. Conserva datos e historial existentes; revisa la [actualización del almacenamiento de auth](/es/database/migrations#authentication-storage) y mantén las migraciones de aplicación ya ejecutadas.

Si otro servicio usa almacenamiento en base de datos, prepara sus tablas antes de iniciar el proceso que las lee. Caché, sesiones, el programador y las colas tienen comandos propios (`cache:migrate`, `session:migrate`, `schedule:migrate` y `queue:migrate`). Elige los que correspondan a tus drivers. Consulta los [comandos de almacenamiento interno](/es/database/commands#internal-storage-commands).

`migrate` admite `--database` para otra conexión; no tiene un flag `--force`. No ejecutes `migrate:fresh`, `db:wipe` ni seeders de demostración como paso habitual de publicación. Consulta [comandos de base de datos](/es/database/commands).

HTTP no inicia automáticamente workers de colas persistentes ni un scheduler CLI. Si los utilizas, crea servicios independientes con el mismo código, configuración y clave; sigue las guías de [colas](/es/queues/workers) y [consola y tareas](/es/console). Reinícialos también al actualizar código.

## Concurrencia y verificación

Un worker no hace duradero el estado de memoria. Antes de aumentar workers o réplicas, revisa [sesiones](/es/sessions/stores-and-concurrency), [grupos Realtime](/es/realtime/groups-and-deployment), [eventos MCP](/es/mcp/advanced-workflows), [caché](/es/cache) y [logs](/es/logging/rotation-and-lifecycle). Un almacén compartido no sustituye por sí solo el registro de conexiones Realtime.

Verifica el backend privado y después el dominio público. `/up`, si conservas la ruta predeterminada, devuelve 200 normalmente y 503 durante mantenimiento; no comprueba automáticamente bases de datos. Prueba una ruta real, archivos públicos, sesión segura y WebSocket/SSE si existen. [Salud y respuestas predeterminadas](/es/deployment/health-and-default-responses).

Para una interrupción programada, `uv run --no-sync orionis down` escribe el marcador de mantenimiento para los procesos que comparten su almacenamiento; no interrumpe operaciones ya iniciadas. Detén los procesos, publica y verifica; `uv run --no-sync orionis up` restaura disponibilidad. Investiga fallos de arranque en el supervisor y [Logs](/es/logging).

Continúa con [Windows Server](/es/deployment/windows-server), [Linux](/es/deployment/linux) o [Docker](/es/deployment/docker), y revisa [el contrato del proxy](/es/deployment/reverse-proxies).

El archivo `reactor` que aún incluya tu aplicación es un lanzador de compatibilidad; no es requisito del CLI instalado. Conserva los archivos propios de tu proyecto sin convertir ese archivo en una dependencia del despliegue.
