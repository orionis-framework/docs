---
title: "Comandos incluidos"
description: "Catálogo completo de los 76 comandos nativos de Orionis, organizado por tarea y vinculado a cada referencia de argumentos y opciones."
editUrl: true
lastUpdated: false
---

Ejecuta `uv run orionis reactor` para [explorar y revisar comandos](/es/console/reactor) de forma interactiva. La CLI abre el explorador por separado de las 76 firmas registradas.

El registro nativo de Reactor incluye **76 comandos**. Las referencias de esta sección cubren sus argumentos, opciones, valores predeterminados, efectos y ejemplos de ejecución. La aplicación puede incorporar firmas adicionales mediante clases y [rutas de consola](/es/console/command-routing).

Ejecuta **`uv run orionis ...` desde la raíz de tu aplicación existente**. Así se utiliza su entorno y se carga su bootstrap. Consulta primero el registro y la ayuda:

```shell
uv run orionis list

uv run orionis make:console-command --help
```

`list` muestra las firmas registradas; `COMANDO --help` consulta el parser de una firma sin ejecutar su operación. `-h` es su forma corta. Las opciones y aliases que se muestran en cada página son los realmente definidos, incluidos los heredados por los generadores y los comandos Database. Las opciones largas no se abrevian.

## Elegir la referencia

| Familia | Cantidad | Contenido |
|---|---|---|
| [Generadores de código](/es/console/built-in-generators) | 24 | Crear los 24 componentes disponibles mediante stubs. |
| [Comandos de aplicación y mantenimiento](/es/console/built-in-application) | 16 | Servidor, pruebas, inspección, limpieza, claves y paquetes. |
| [Comandos de bases de datos](/es/console/built-in-database) | 11 | Inspección, migraciones, reversión, seeders y borrado. |
| [Comandos de workers y scheduler](/es/console/built-in-workers) | 11 | Preparación de tablas de colas y scheduler, workers, operaciones sobre fallos y MCP. |
| [Comandos adicionales de almacenamiento interno](/es/database/commands#internal-storage-commands) | 3 | Tablas de autenticación, cache y sesiones; las de colas y scheduler se cubren en la referencia de workers. |
| [Bootstrap y recuperación del proyecto](/es/console/built-in-bootstrap) | 7 | Habilitar contextos y recuperar configuración faltante. |
| [Renderizador de Inertia](/es/inertia/rendering) | 3 | Iniciar, consultar y detener el renderizador local. |
| [Vite en Jinja](/es/views/vite) | 1 | Resolver las rutas de compilación del cliente y del servidor de desarrollo. |

## Índice de firmas

Cada enlace lleva a las opciones y ejemplos completos de ese comando.

| Comando | Propósito |
|---|---|
| [`about`](/es/console/built-in-application#command-about) | Muestra metadatos del framework instalado. |
| [`auth:migrate`](/es/database/commands#auth-migrate) | Crea las tablas internas de roles, permisos, sus relaciones, tokens personales, recuperación de contraseñas y refresh JWT de emisores habilitados. |
| [`bootstrap:ai`](/es/console/built-in-bootstrap#command-bootstrap-ai) | Habilita rutas de servidores MCP. |
| [`bootstrap:api`](/es/console/built-in-bootstrap#command-bootstrap-api) | Habilita el contexto de rutas API. |
| [`bootstrap:config`](/es/console/built-in-bootstrap#command-bootstrap-config) | Restaura archivos oficiales de configuración faltantes. |
| [`bootstrap:console`](/es/console/built-in-bootstrap#command-bootstrap-console) | Habilita rutas y directorios de consola. |
| [`bootstrap:lifespan`](/es/console/built-in-bootstrap#command-bootstrap-lifespan) | Crea e integra callbacks del ciclo de vida. |
| [`bootstrap:web`](/es/console/built-in-bootstrap#command-bootstrap-web) | Habilita el contexto de rutas web. |
| [`bootstrap:websocket`](/es/console/built-in-bootstrap#command-bootstrap-websocket) | Habilita las rutas WebSocket. |
| [`cache:migrate`](/es/database/commands#cache-migrate) | Crea las tablas SQL faltantes de cache y locks. |
| [`clear:cache`](/es/console/built-in-application#command-clear-cache) | Vacía un store de caché concreto o el predeterminado. |
| [`clear:logs`](/es/console/built-in-application#command-clear-logs) | Elimina los archivos de log del framework. |
| [`clear:testing`](/es/console/built-in-application#command-clear-testing) | Borra los resultados de pruebas guardados en caché. |
| [`clear:views`](/es/console/built-in-application#command-clear-views) | Elimina bytecode de las vistas compiladas. |
| [`db:seed`](/es/console/built-in-database#command-db-seed) | Ejecuta los seeders pendientes. |
| [`db:show`](/es/console/built-in-database#command-db-show) | Inspecciona la base y resume sus tablas. |
| [`db:table`](/es/console/built-in-database#command-db-table) | Muestra la estructura de una tabla. |
| [`db:wipe`](/es/console/built-in-database#command-db-wipe) | Elimina los objetos de usuario de una base de datos. |
| [`down`](/es/console/built-in-application#command-down) | Activa el estado de mantenimiento HTTP. |
| [`env`](/es/console/built-in-application#command-env) | Muestra el entorno de la aplicación. |
| [`inertia:start-ssr`](/es/inertia/rendering) | Inicia el renderizador SSR local en primer plano. |
| [`inertia:status`](/es/inertia/rendering) | Consulta el bloqueo del supervisor SSR local. |
| [`inertia:stop-ssr`](/es/inertia/rendering) | Solicita al supervisor local que detenga su renderizador. |
| [`key:generate`](/es/console/built-in-application#command-key-generate) | Genera y guarda la clave de cifrado de la aplicación. |
| [`list`](/es/console/built-in-application#command-list) | Lista el registro de comandos cargado por Reactor. |
| [`make:console-command`](/es/console/built-in-generators#command-make-console-command) | Crea un comando con firma única y descripción. |
| [`make:console-listener`](/es/console/built-in-generators#command-make-console-listener) | Crea un listener de tareas de consola. |
| [`make:contract`](/es/console/built-in-generators#command-make-contract) | Genera un contrato de servicio. |
| [`make:database-migration`](/es/console/built-in-generators#command-make-database-migration) | Crea una migración con marca de tiempo. |
| [`make:database-schema`](/es/console/built-in-generators#command-make-database-schema) | Genera una definición de tabla reutilizable. |
| [`make:database-seeder`](/es/console/built-in-generators#command-make-database-seeder) | Genera un seeder de base de datos. |
| [`make:facade`](/es/console/built-in-generators#command-make-facade) | Genera una fachada y su interfaz de tipos. |
| [`make:factory`](/es/console/built-in-generators#command-make-factory) | Genera una factory asociada a un modelo. |
| [`make:http-controller`](/es/console/built-in-generators#command-make-http-controller) | Crea un controlador resource o invokable. |
| [`make:http-middleware`](/es/console/built-in-generators#command-make-http-middleware) | Genera un middleware HTTP. |
| [`make:http-schema`](/es/console/built-in-generators#command-make-http-schema) | Crea un esquema de validación HTTP. |
| [`make:http-schema-rule`](/es/console/built-in-generators#command-make-http-schema-rule) | Genera una regla de validación personalizada. |
| [`make:job`](/es/console/built-in-generators#command-make-job) | Crea un job asíncrono de colas. |
| [`make:mail`](/es/console/built-in-generators#command-make-mail) | Crea una clase de correo reutilizable. |
| [`make:mcp-prompt`](/es/console/built-in-generators#command-make-mcp-prompt) | Genera un prompt MCP. |
| [`make:mcp-resource`](/es/console/built-in-generators#command-make-mcp-resource) | Genera un recurso MCP. |
| [`make:mcp-server`](/es/console/built-in-generators#command-make-mcp-server) | Genera un servidor MCP. |
| [`make:mcp-tool`](/es/console/built-in-generators#command-make-mcp-tool) | Genera una herramienta MCP. |
| [`make:model`](/es/console/built-in-generators#command-make-model) | Crea un modelo del ORM. |
| [`make:provider`](/es/console/built-in-generators#command-make-provider) | Crea un provider eager o diferido. |
| [`make:realtime-hub`](/es/console/built-in-generators#command-make-realtime-hub) | Crea un hub de métodos remotos. |
| [`make:realtime-socket`](/es/console/built-in-generators#command-make-realtime-socket) | Crea un handler WebSocket de Realtime. |
| [`make:service`](/es/console/built-in-generators#command-make-service) | Genera una clase de servicio. |
| [`make:test`](/es/console/built-in-generators#command-make-test) | Crea un caso de prueba de la aplicación. |
| [`mcp:list`](/es/console/built-in-workers#command-mcp-list) | Lista servidores MCP HTTP y locales. |
| [`mcp:start`](/es/console/built-in-workers#command-mcp-start) | Inicia un servidor MCP local mediante STDIO. |
| [`migrate`](/es/console/built-in-database#command-migrate) | Aplica migraciones pendientes y puede ejecutar seeders. |
| [`migrate:fresh`](/es/console/built-in-database#command-migrate-fresh) | Reconstruye el historial y vuelve a aplicar migraciones. |
| [`migrate:refresh`](/es/console/built-in-database#command-migrate-refresh) | Revierte lotes y aplica de nuevo las migraciones pendientes. |
| [`migrate:reset`](/es/console/built-in-database#command-migrate-reset) | Revierte todas las migraciones aplicadas. |
| [`migrate:rollback`](/es/console/built-in-database#command-migrate-rollback) | Revierte el lote más reciente o varios lotes. |
| [`migrate:status`](/es/console/built-in-database#command-migrate-status) | Muestra migraciones aplicadas y pendientes. |
| [`optimize`](/es/console/built-in-application#command-optimize) | Valida la sintaxis Python del proyecto. |
| [`optimize:clear`](/es/console/built-in-application#command-optimize-clear) | Elimina los artefactos compilados de la aplicación. |
| [`packages`](/es/console/built-in-application#command-packages) | Instala extras y grupos opcionales del catálogo de Orionis. |
| [`queue:clear`](/es/console/built-in-workers#command-queue-clear) | Vacía una cola, incluidos jobs retrasados o reservados. |
| [`queue:failed`](/es/console/built-in-workers#command-queue-failed) | Lista los jobs con fallo terminal. |
| [`queue:forget`](/es/console/built-in-workers#command-queue-forget) | Elimina un registro de fallo. |
| [`queue:migrate`](/es/console/built-in-workers#command-queue-migrate) | Crea las tablas SQL de colas y fallos que faltan, conservando los datos. |
| [`queue:retry`](/es/console/built-in-workers#command-queue-retry) | Reenvía un job fallido identificado. |
| [`queue:work`](/es/console/built-in-workers#command-queue-work) | Consume jobs persistidos en una conexión de colas. |
| [`route:list`](/es/console/built-in-application#command-route-list) | Inspecciona las rutas HTTP registradas. |
| [`schedule:list`](/es/console/built-in-workers#command-schedule-list) | Inspecciona las tareas definidas por el scheduler. |
| [`schedule:migrate`](/es/console/built-in-workers#command-schedule-migrate) | Crea la tabla nativa del scheduler sin arrancar tareas. |
| [`schedule:work`](/es/console/built-in-workers#command-schedule-work) | Inicia el proceso del scheduler. |
| [`seed`](/es/console/built-in-database#command-seed) | Ejecuta los seeders pendientes. |
| [`serve`](/es/console/built-in-application#command-serve) | Inicia Granian, ejecuta Vite con `--hot` o [depura un controlador](/es/console/built-in-application#serve-debugger) con `--debugger`. Define `APP_PORT` y `VITE_PORT` en `.env` o usa `--port` y `--vite-port`. |
| [`session:migrate`](/es/database/commands#session-migrate) | Crea la tabla SQL configurada para sesiones. |
| [`test`](/es/console/built-in-application#command-test) | Ejecuta las pruebas de la aplicación. |
| [`up`](/es/console/built-in-application#command-up) | Desactiva el estado de mantenimiento HTTP. |
| [`vite:paths`](/es/console/built-in-application#command-vite-paths) | Muestra el disco público y las rutas de Vite en JSON. |

## Interpretar resultados

Reactor devuelve el entero retornado por `handle()`; un retorno que no es entero se convierte en `0`. Una excepción ordinaria gestionada por Reactor produce `1`; los errores de arranque o infraestructura pueden propagarse. El parser termina con `0` al pedir ayuda y `2` ante un error de argumentos.

Un generador devuelve `1` cuando informa de un error al crear archivos, incluido un destino que ya existe. Las referencias de `packages`, `test`, `db:wipe` y los workers describen sus códigos de salida específicos.

Para encadenar comandos desde código e inyectar servicios consulta la guía de [Reactor y ejecución programática](/es/console/reactor-and-injection).

`tests` es el alias de ejecución del runner `test`, no una clase nativa adicional. Un comando `tests` propio de la aplicación tiene precedencia. El registro nativo contiene 76 firmas; `list` puede mostrar más por las extensiones del proyecto.

Prueba un comando cuyo método asíncrono no tenga dependencias. La consola resuelve normalmente las dependencias adicionales.

```python
async def check_command(command):
    result = await command.handle()
    return result if isinstance(result, int) else 0
```
