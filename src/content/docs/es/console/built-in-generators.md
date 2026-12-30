---
title: "Generadores de código"
description: "Referencia de los 24 comandos make: incluidos: archivos, argumentos, opciones y comportamiento de generación."
editUrl: true
lastUpdated: false
---

Los generadores crean archivos a partir de los stubs incluidos en Orionis. Se ejecutan desde la raíz de la aplicación y usan sus rutas efectivas; los directorios de esta guía son los valores predeterminados del framework.

Todos reciben `name` como cadena posicional obligatoria y `-h` / `--help` para consultar ayuda. Solo los comandos que lo indican tienen opciones adicionales. **Ninguno ofrece sobrescritura ni `--force`**: se crea el archivo de manera exclusiva y un destino existente produce un error.

El stub común acepta `/` y `\` como separadores, crea subdirectorios y normaliza los directorios/nombres de archivo a minúsculas. Las palabras separadas por `_` forman el nombre de clase y cada generador agrega su prefijo/sufijo cuando corresponde. Por ejemplo, `sales/report_export` con `make:console-command` produce `app/console/commands/sales/report_export_command.py` y `ReportExportCommand`. **No separa CamelCase en snake_case**: `ReportExport` produce `reportexport_command.py`. El generador de factories tiene su propia normalización, descrita más abajo.

Los generadores rechazan los nombres absolutos, los segmentos vacíos, `.`, `..`, los guiones y los nombres de módulo inválidos. Informan los errores de nombre, tipo y acceso al sistema de archivos y devuelven el código `1`. La generación correcta devuelve `0`.

Usa nombres libres en tu aplicación existente. Para completar el ciclo de generación, implementación, ejecución y pruebas, sigue [tu primer comando](/es/console#create-first-command). Cada apartado describe un generador independiente. Los comandos de consola se descubren al cargar su directorio en una nueva ejecución del CLI; generar un componente no ejecuta su lógica ni añade por sí mismo providers, rutas o calendarios.

<a id="command-make-console-command"></a>

## make:console-command

Crea un comando con firma única y descripción.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |
| `--signature` / `-s` | str, obligatorio | — | Firma única de registro del comando. |
| `--description` / `-d` | str, opcional | `A custom console command.` | Descripción breve incluida en la ayuda. |

`--signature` / `-s` es obligatorio y debe cumplir el formato de firma del CLI; también se comprueba que Reactor no tenga ya esa firma. `--description` / `-d` es opcional; al omitirlo se escribe `A custom console command.`. El archivo deriva de `console_command.stub`; su método `handle()` es el punto de entrada.

**Destino predeterminado:** `app/console/commands`. Sufijo de clase/archivo: `Command`.

```shell
uv run orionis make:console-command reports/export --signature reports:export --description "Export reports"
```

Prueba un comando cuyo método asíncrono no tenga dependencias. La consola resuelve normalmente las dependencias adicionales.

```python
async def check_command(command):
    result = await command.handle()
    return result if isinstance(result, int) else 0
```

<a id="command-make-console-listener"></a>

## make:console-listener

Crea un listener de tareas de consola.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Genera la estructura de listener de eventos de ejecución de comandos. Su creación no lo registra automáticamente en una tarea.

**Destino predeterminado:** `app/console/listeners`. Sufijo de clase/archivo: `Listener`.

```shell
uv run orionis make:console-listener report_events
```

<a id="command-make-contract"></a>

## make:contract

Genera un contrato de servicio.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Aplica el prefijo `I` a la clase cuando todavía no empieza por él; no antepone ese prefijo al nombre del archivo. `report_store` produce `report_store.py` con `IReportStore`.

**Destino predeterminado:** `app/contracts`. Sufijo de clase/archivo: ninguno.

```shell
uv run orionis make:contract report_store
```

<a id="command-make-database-migration"></a>

## make:database-migration

Crea una migración con marca de tiempo.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Añade `mYYYYMMDDHHMMSS_` al archivo usando `DateTime.now()` y deriva la clase del nombre sin esa marca. Admite subdirectorios. No ejecuta la migración ni agrega opciones de tabla; las operaciones se escriben en `up()` / `down()`. Generar el mismo nombre durante el mismo segundo puede encontrar un archivo ya existente.

**Destino predeterminado:** `database/migrations`. Sufijo de clase/archivo: ninguno.

```shell
uv run orionis make:database-migration create_products
```

Usa únicamente una migración pendiente en una base de pruebas vacía y desechable. La reversión puede eliminar datos.

```python
from orionis.support.facades import DateTime

print(DateTime.now().format("YYYYMMDDHHmmss"))


async def test_migration(migration, inspect_schema):
    await migration.up()
    try:
        return await inspect_schema()
    finally:
        await migration.down()
```

<a id="command-make-database-schema"></a>

## make:database-schema

Genera una definición de tabla reutilizable.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del módulo; admite subdirectorios. |

Usa `database_schema.stub` y añade el sufijo `Schema` al nombre del archivo. Genera un módulo con `TABLE: Final[TableDefinition | None] = None`, sin clase contenedora. Sustituye `None` por la definición completa e importa `TABLE` desde una migración o desde la API de esquemas; crear el archivo no crea una tabla. Consulta [el stub y su uso](/es/database/schema#schema-generator).

**Destino predeterminado:** `database/schemas`. Sufijo del archivo: `Schema`; constante exportada: `TABLE`.

```shell
uv run orionis make:database-schema products
```

<a id="command-make-database-seeder"></a>

## make:database-seeder

Genera un seeder de base de datos.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

El generador usa `database_seeder.stub` y añade al archivo el prefijo `sYYYYMMDDHHMMSS_` con la hora de la aplicación. Por ejemplo, `catalog` genera la clase `CatalogSeeder`. Ejecuta los seeders pendientes con `seed` o `db:seed`.

**Destino predeterminado:** `database/seeders`. Sufijo de clase/archivo: `Seeder`.

```shell
uv run orionis make:database-seeder catalog
```

<a id="command-make-facade"></a>

## make:facade

Genera una fachada y su interfaz de tipos.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |
| `--accessor` / `-a` | str, obligatorio | — | Identificador de servicio del contenedor. |
| `--contract` | str, opcional | `None` | Clase cualificada del servicio que define la interfaz de tipos. |

La fachada `.py` resuelve el servicio identificado por `--accessor`. Vincula ese identificador en tu provider. Al indicar `--contract modulo.Clase` o `--contract modulo:Clase`, el generador lee el código Python y escribe las firmas en un archivo `.pyi` del mismo nombre, incluidas las de métodos heredados y sobrecargas. Si omites la opción, la clase de la interfaz queda vacía. Si la escritura de la interfaz produce un error de archivo, tipo o valor, el generador elimina el archivo de implementación recién creado.

**Destino predeterminado:** `app/facades`. Sufijo de clase/archivo: ninguno.

El segundo ejemplo utiliza `InventoryCatalog`, definido en [el comando completo con servicios](/es/console/creating-commands#complete-command). El accessor sigue requiriendo un binding en el provider de la aplicación antes de usar la fachada.

```shell
uv run orionis make:facade reporting --accessor app.reporting
uv run orionis make:facade inventory --accessor docs.inventory --contract app.services.inventory_report_service.InventoryCatalog
```

<a id="command-make-factory"></a>

## make:factory

Genera una factory asociada a un modelo.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |
| `--model` / `-m` | str, opcional | Inferido del nombre | Modelo de la factory, relativo al directorio de modelos. |

`--model` / `-m` es opcional. Si se omite, infiere el modelo retirando `Factory` del nombre de clase y conservando los subdirectorios. A diferencia del stub común, separa CamelCase/acrónimos al normalizar los módulos a snake_case. `sales/OrderFactory` genera `sales/order_factory.py`. Valida identificadores Python y palabras reservadas; la ruta de modelos debe formar un paquete importable dentro del proyecto. No crea el modelo al que apunta el import.

**Destino predeterminado:** `database/factories`. Sufijo de clase/archivo: `Factory`.

```shell
uv run orionis make:factory sales/OrderFactory --model sales/Order
```

<a id="command-make-http-controller"></a>

## make:http-controller

Crea un controlador resource o invokable.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |
| `--invoke` | Bandera, opcional | `False` | Generar una sola acción __call__. |
| `--api` | Bandera, opcional | `False` | Usar import y anotaciones JSONResponse. |

Por defecto genera `index`, `create`, `store`, `show`, `edit`, `update` y `destroy`. `--invoke` (`False` por defecto) cambia esa estructura por una sola acción `__call__` cuando se activa. `--api` (`False` por defecto) cambia el import y las anotaciones de retorno de `HttpResponse` a `JSONResponse`; se puede combinar con `--invoke`. Las acciones generadas contienen documentación y todavía deben implementarse: la anotación no construye una respuesta ni convierte valores por sí sola.

**Destino predeterminado:** `app/http/controllers`. Sufijo de clase/archivo: `Controller`.

```shell
uv run orionis make:http-controller user --invoke --api
```

<a id="command-make-http-middleware"></a>

## make:http-middleware

Genera un middleware HTTP.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Usa `http_middleware.stub`, con `BaseMiddleware` y `handle(request, call_next)`. El archivo no queda asignado automáticamente a rutas o middleware globales.

**Destino predeterminado:** `app/http/middleware`. Sufijo de clase/archivo: `Middleware`.

```shell
uv run orionis make:http-middleware measure_latency
```

```python
async def test_middleware(middleware, request, call_next):
    return await middleware.handle(request, call_next)
```

<a id="command-make-http-schema"></a>

## make:http-schema

Crea un esquema de validación HTTP.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Usa `http_schema.stub`. Completa sus campos y reglas antes de inyectarlo en una acción.

**Destino predeterminado:** `app/http/schemas`. Sufijo de clase/archivo: `Schema`.

```shell
uv run orionis make:http-schema create_order
```

<a id="command-make-http-schema-rule"></a>

## make:http-schema-rule

Genera una regla de validación personalizada.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Usa `http_schema_rule.stub` y el sufijo `Rule`. Implementa `async def enforce(self, field, value, instance) -> bool`. El método generado lanza `NotImplementedError` hasta que definas la validación.

**Destino predeterminado:** `app/http/schemas/rules`. Sufijo de clase/archivo: `Rule`.

```shell
uv run orionis make:http-schema-rule valid_reference
```

Pasa una regla cuya lógica de validación ya esté implementada.

```python
async def check_rule(rule, schema):
    return await rule.enforce("name", "Orionis", schema)
```

<a id="command-make-job"></a>

## make:job

Crea un job asíncrono de colas.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

La [plantilla `job.stub`](/es/queues/jobs-and-dispatch#generator) de Orionis genera una clase con sufijo `Job` y acepta `record_id: int | str | None`. Su método `uniqueId()` devuelve ese identificador. Tanto `unique` como `unique_until_processing` vienen en `False`. Activa una de las dos opciones para [evitar duplicados](/es/queues/jobs-and-dispatch#jobs-unicos). Completa el estado serializable y `handle()` antes de enviar el job. El comando solo crea el archivo.

**Destino predeterminado:** `app/jobs`. Sufijo de clase/archivo: `Job`.

```shell
uv run orionis make:job generate_report
```

```python
def inspect_job(job_type):
    job = job_type(record_id=42)
    return job.uniqueId()
```

<a id="command-make-mail"></a>

## make:mail

Crea una clase de correo reutilizable.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Usa `mail.stub` bajo el directorio de notificaciones. No envía correos al generar el archivo.

**Destino predeterminado:** `app/notifications`. Sufijo de clase/archivo: `Mail`.

```shell
uv run orionis make:mail welcome
```

<a id="command-make-mcp-prompt"></a>

## make:mcp-prompt

Genera un prompt MCP.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Usa `mcp_prompt.stub` y el sufijo `Prompt`. Completa sus argumentos y mensajes y regístralo en un servidor.

**Destino predeterminado:** `app/mcp/prompts`. Sufijo de clase/archivo: `Prompt`.

```shell
uv run orionis make:mcp-prompt summarize_catalog
```

<a id="command-make-mcp-resource"></a>

## make:mcp-resource

Genera un recurso MCP.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Usa `mcp_resource.stub` y el sufijo `Resource`. El archivo no queda expuesto hasta registrarlo en un servidor.

**Destino predeterminado:** `app/mcp/resources`. Sufijo de clase/archivo: `Resource`.

```shell
uv run orionis make:mcp-resource catalog
```

<a id="command-make-mcp-server"></a>

## make:mcp-server

Genera un servidor MCP.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Usa `mcp_server.stub` y el sufijo `Server`. El servidor debe registrarse después con sus componentes y transporte.

**Destino predeterminado:** `app/mcp/servers`. Sufijo de clase/archivo: `Server`.

```shell
uv run orionis make:mcp-server catalog
```

<a id="command-make-mcp-tool"></a>

## make:mcp-tool

Genera una herramienta MCP.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Usa `mcp_tool.stub` y el sufijo `Tool`. Completa la herramienta y añádela al servidor correspondiente.

**Destino predeterminado:** `app/mcp/tools`. Sufijo de clase/archivo: `Tool`.

```shell
uv run orionis make:mcp-tool search_catalog
```

<a id="command-make-model"></a>

## make:model

Crea un modelo del ORM.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Utiliza `model.stub`, sin agregar un sufijo a la clase. No crea migraciones, tablas ni factories automáticamente.

**Destino predeterminado:** `app/models`. Sufijo de clase/archivo: ninguno.

```shell
uv run orionis make:model product
```

<a id="command-make-provider"></a>

## make:provider

Crea un provider eager o diferido.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |
| `--deferred` | Bandera, opcional | `False` | Seleccionar el stub de provider diferido. |

`--deferred` es una bandera opcional, `False` por defecto. Selecciona `provider_deferred.stub` en lugar de `provider_eager.stub`. La generación del archivo no lo incorpora por sí misma a la lista de providers de la aplicación.

**Destino predeterminado:** `app/providers`. Sufijo de clase/archivo: `Provider`.

```shell
uv run orionis make:provider reporting --deferred
```

<a id="command-make-realtime-hub"></a>

## make:realtime-hub

Crea un hub de métodos remotos.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Usa `realtime_hub.stub` y el sufijo `Hub`. No inicia conexiones ni registra automáticamente el hub en un endpoint.

**Destino predeterminado:** `app/realtime/hubs`. Sufijo de clase/archivo: `Hub`.

```shell
uv run orionis make:realtime-hub chat
```

<a id="command-make-realtime-socket"></a>

## make:realtime-socket

Crea un handler WebSocket de Realtime.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Usa `realtime_socket.stub` y el sufijo `Socket`. El handler todavía debe registrarse en las rutas WebSocket de la aplicación.

**Destino predeterminado:** `app/realtime/sockets`. Sufijo de clase/archivo: `Socket`.

```shell
uv run orionis make:realtime-socket chat
```

<a id="command-make-service"></a>

## make:service

Genera una clase de servicio.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Utiliza `service.stub`. El contenedor y el registro de un contrato dependen de la configuración que implemente la aplicación; el comando solo crea el archivo.

**Destino predeterminado:** `app/services`. Sufijo de clase/archivo: ninguno.

```shell
uv run orionis make:service report_service
```

<a id="command-make-test"></a>

## make:test

Crea un caso de prueba de la aplicación.

| Argumento u opción | Tipo y presencia | Valor efectivo al omitir | Propósito |
|---|---|---|---|
| `name` | str, obligatorio | — | Nombre del archivo/clase; admite subdirectorios cuando se usa el generador. |

Añade `test_` al archivo si no lo tiene y permite subdirectorios: `services/report` crea `tests/services/test_report.py`. No ejecuta el test generado.

**Destino predeterminado:** `tests`. Sufijo de clase/archivo: ninguno.

```shell
uv run orionis make:test services/report
```

La generación prepara código: no registra providers, crea tablas, publica endpoints ni ejecuta jobs por sí misma. Consulta [Controladores](/es/http/controllers), [Middleware](/es/http/middleware), [Schemas](/es/validation), [ORM](/es/orm), [Mail](/es/mail), [Queues](/es/queues), [Realtime](/es/realtime) y [MCP](/es/mcp) para implementar cada componente.
