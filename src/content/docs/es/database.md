---
title: "Bases de datos"
description: "Arquitectura SQL, conexiones, fachada DB, consultas, esquemas y transacciones de Orionis."
editUrl: true
lastUpdated: false
---

Database administra conexiones SQL con nombre y proporciona la infraestructura de consultas, transacciones, esquemas, migraciones y seeders. Puedes ejecutar SQL, utilizar el constructor de consultas o trabajar con modelos del [ORM](/es/orm). Las tres alternativas comparten el gestor y las transacciones.

Las operaciones de E/S se esperan con `await`. Elegir una conexión, construir una consulta o definir una tabla son operaciones síncronas; una operación terminal como `get()` o `insert()` sí ejecuta SQL.

## Comprobar la primera conexión SQLite

Configura `DB_CONNECTION=sqlite` y una ubicación SQLite con permiso de escritura en la [configuración de la base de datos](/es/database/configuration). Llama a esta función desde un controlador o comando asíncrono después de arrancar la aplicación. Puedes hacerlo antes de crear tablas o ejecutar migraciones.

```python
from orionis.support.facades import DB


async def check_sqlite() -> int:
    rows = await DB.select("SELECT :number AS total", {"number": 3})
    return rows[0]["total"]
```

`await check_sqlite()` devuelve el entero `3`. El SQL da nombre al parámetro y a la columna del resultado. `DB.select()` devuelve una lista de diccionarios, uno por fila, o una lista vacía cuando la consulta no encuentra filas.

## Arquitectura

```mermaid
flowchart TD
    A["config/database.py + .env"] --> B["ConnectionManager"]
    C["DB / IQueryBuilder"] --> D["RawQueryBuilder"]
    E["Model / Builder"] --> F["Query plans"]
    D --> F
    C -->|"SQL + bindings"| G["Connection"]
    F --> H["SQLCompiler"]
    H --> G
    B --> G
    G --> I{"Driver"}
    I --> J["Async engine"]
    I --> K["Redshift: Core + reserved worker"]
    J --> L["Database server / SQLite"]
    K --> L
    L --> M["Dictionaries, affected rows, InsertResult or models"]
```

| Componente | Responsabilidad |
|---|---|
| `BootstrapDatabase` | Lee el entorno y valida la configuración tipada. |
| `ConnectionManager` / `IConnectionManager` | Resuelve y reutiliza conexiones por nombre. |
| `DB` / `IQueryBuilder` | Selecciona tabla, ejecuta SQL y controla transacciones sin modelos. |
| `RawQueryBuilder` | Construye planes de consulta sobre tablas. |
| `Model` / `Builder` | Añaden atributos, persistencia y relaciones. |
| `SQLCompiler` | Traduce planes y definiciones al dialecto elegido. |
| `Connection` / `IConnection` | Adquiere recursos, ejecuta, materializa resultados y administra transacciones. |
| `Schema`, migrador y seeders | Definen estructuras, aplican cambios y cargan datos. |

## Primera consulta desde un controlador

Configura una conexión y crea tus tablas mediante [migraciones](/es/database/migrations). Este ejemplo supone una tabla `notes` con columnas `id` y `body`. Registra el controlador mediante [rutas HTTP](/es/http/routing):

```python
from orionis.http import JSONResponse
from orionis.support.facades import DB


class NoteController:
    async def index(self) -> JSONResponse:
        notes = await (
            DB.table("notes")
            .select("id", "body")
            .orderBy("id")
            .limit(20)
            .get()
        )
        return JSONResponse({"notes": notes.all()})
```

Importa la fachada desde `orionis.support.facades`. La aplicación registra sus servicios durante el arranque. En servicios, comandos, jobs y componentes MCP asíncronos se utiliza la misma API; también puedes inyectar `IQueryBuilder` o `IConnectionManager`.

## Tablas dentro de un esquema

Usa `DB.table("esquema.tabla")`, por ejemplo `DB.table("sales.products")`. Para elegir además una conexión registrada, escribe `DB.connection("reporting").table("sales.products")`. El esquema pertenece a la base de datos seleccionada; no es el nombre de la conexión.

El [constructor de consultas](/es/database/query-builder) explica cómo filtrar, ordenar y obtener resultados, con ejemplos de alias y nombres calificados. Para modelos, declara el esquema en una [TableDefinition](/es/orm/models-and-attributes#schema-table).

## Ciclo de vida

1. La configuración se carga y valida sin conectarse al servidor.
2. El gestor crea y conserva `Connection` al resolver por primera vez su nombre.
3. El engine se crea al necesitar E/S; construir el objeto no comprueba conectividad ni credenciales.
4. Sin transacción explícita, cada operación adquiere una conexión física, abre una transacción temporal, consume sus resultados y confirma o revierte antes de liberarla.
5. Dentro de una transacción explícita, las operaciones de su tarea propietaria reutilizan la misma conexión física.
6. `disconnect()` descarta el engine y conexiones inactivas; un uso posterior puede reconstruirlo. No lo llames por petición ni mientras otras tareas usan el servicio compartido.

## Guías y referencia

[Referencia de comandos de Database](/es/database/commands): sintaxis, argumentos y opciones para migraciones de aplicación, almacenamiento interno, inspección y borrado.

- [Drivers y dependencias](/es/database/drivers): motores y `reactor packages`.
- [Configuración](/es/database/configuration): propiedades y variables de entorno.
- [Gestión de conexiones](/es/database/connections): nombres, inyección y registro.
- [Fachada DB](/es/database/db-facade): sus once métodos de entrada.
- [SQL y resultados](/es/database/raw-queries): bindings, retornos y errores.
- [Constructor de consultas](/es/database/query-builder): consultas sin modelos.
- [Transacciones](/es/database/transactions): contextos, savepoints y concurrencia.
- [Esquemas](/es/database/schema), [migraciones y seeders](/es/database/migrations).
- [Dialectos y producción](/es/database/dialects-and-production).
- [API de conexiones y compilación](/es/database/runtime-api).

Utiliza `DB` para trabajar sin instancias de modelo; su builder devuelve colecciones de diccionarios y no dispara eventos de modelos. Utiliza el [ORM](/es/orm) para estado de entidad, casts, scopes, eventos, relaciones y factories.
