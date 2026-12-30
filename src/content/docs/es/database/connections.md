---
title: "Gestión de conexiones"
description: "Resolución perezosa, nombres, inyección, registro dinámico y API de ConnectionManager."
editUrl: true
lastUpdated: false
---

Cada nombre registrado selecciona ajustes y un objeto `Connection` reutilizable, no una sesión física siempre abierta. El manager conserva los objetos; el motor se abre de forma diferida al ejecutar trabajo SQL. Resolver `connection()` no comprueba disponibilidad.

Usa estas operaciones en el [servicio o controlador de tu aplicación](/es/database#consultar-desde-el-servicio-y-controlador-actuales), con la conexión ya configurada. En los fragmentos de referencia, `db` representa ese gateway (`IQueryBuilder` o `DB.connection(nombre_existente)`), y `connection` una conexión resuelta por el `IConnectionManager` actual; elige el nivel cuyo contrato se describe. Adapta las tablas y columnas a tu dominio, conserva sus filtros y autorización. Los fixtures y comandos completos son comprobaciones opcionales para reproducir datos sintéticos exactos, no pasos previos para usar la API.

## Selección por operación

El comando demuestra tres maneras equivalentes de seleccionar el destino registrado. `DB.connection(name)` devuelve un gateway ORM; `manager.connection(name)` devuelve `IConnection`. El primero construye consultas de filas y el segundo admite SQL o planes estructurados.

| Entrada | Selección |
| --- | --- |
| `DB.table("notes", connection="reporting")` | El builder nuevo conserva el nombre `reporting`. |
| `DB.connection("reporting").table("notes")` | Otro gateway limita sus operaciones a ese nombre. |
| `await DB.select(sql, bindings, name="reporting")` | Override explícito para una operación SQL. |
| `manager.connection("reporting")` | Objeto de conexión directa cacheado. |

Un nombre explícito tiene prioridad sobre el del gateway, después la conexión contextual de migración/seeder y finalmente el default del manager. No cambies el default compartido para una petición o tenant. Una transacción exige la misma conexión y la tarea que la posee.

## Registrar una segunda conexión

Para un destino duradero de la aplicación, crea `app/providers/reporting_provider.py`:

```python
"""Register a stable named database during application startup."""

from orionis.container.providers import ServiceProvider
from orionis.database.contracts import IConnectionManager
from orionis.environment import Env
from orionis.foundation.config.database import SQLite


class ReportingProvider(ServiceProvider):
    """Register application-owned settings before requests use them."""

    async def boot(self) -> None:
        """Add the reporting database without changing the default connection.

        Returns
        -------
        None
            Publish validated settings in the application's registry.
        """
        manager = await self.app.make(IConnectionManager)
        settings = SQLite(database=Env.get("REPORTING_DB_DATABASE", "database/reporting.sqlite"))
        if manager.hasConnection("reporting"):
            raise RuntimeError("The reporting connection name is already registered")
        manager.addConnection("reporting", settings.toDict())
```

Añade `ReportingProvider` al `app.withProviders(...)` existente antes de `app.create()` en `bootstrap/app.py`. Conserva los otros proveedores. Debe existir el directorio padre `database`. La variable opcional `REPORTING_DB_DATABASE` pertenece a este ejemplo, no al catálogo nativo. Los ajustes se publican durante el arranque; registrarlos no crea tablas.

También puedes añadir `reporting=SQLite(...)` a la factoría `Connections(...)` existente de `config/database.py`. Los nombres públicos adicionales se conservan en `toDict()`, pero `Database.default` tipado solo admite los seis nombres incorporados. Selecciona expresamente otros nombres o cambia deliberadamente un default registrado durante el arranque. `addConnection()` comprueba nombre y mapping, no cada opción del motor; construye primero la entidad tipada para validarlas.

```python
from app.providers.reporting_provider import ReportingProvider

app.withProviders(ReportingProvider)
app.create()
database_config = app.config("database")
```

## ConnectionManager

`ConnectionManager(app: IApplication)` consume `app.config("database")` como entidad `Database` o diccionario. El contenedor la registra como singleton bajo `IConnectionManager`. Estos son todos sus métodos públicos:

### connection()

```text
def connection(self, name: str | None = None) -> IConnection:
```

Resuelve `name` o el predeterminado; crea y cachea `Connection` en el primer acceso. No hace E/S todavía. Nombre desconocido: `ConnectionNotFoundException`. Driver inválido: `UnsupportedDriverException` al construir la conexión.

```python
report = manager.connection("reporting")
print(report.getName())  # reporting
```

### addConnection()

```text
def addConnection(self, name: str, config: dict[str, Any]) -> None:
```

Registra o reemplaza configuración; nombre vacío produce `ValueError` y configuración no `dict` produce `TypeError`. Conserva el diccionario recibido. Una conexión cacheada sigue usando su copia anterior hasta desconectarla.

```python
if not manager.hasConnection("sample_notes"):
    manager.addConnection("sample_notes", {"driver": "sqlite", "database": ":memory:"})
    print(manager.connection("sample_notes").getName())
```

### hasConnection()

```text
def hasConnection(self, name: str) -> bool:
```

Comprueba registro, no conectividad. La búsqueda distingue mayúsculas y minúsculas.

```python
if manager.hasConnection("reporting"):
    report = manager.connection("reporting")
    print(report.getName())
```

### getDefaultName()

```text
def getDefaultName(self) -> str:
```

Devuelve el valor predeterminado configurado, conservando la coincidencia exacta y sus mayúsculas. Si no existe ese nombre registrado, el constructor intenta su forma minúscula. No abre una conexión física.

```python
name = manager.getDefaultName()
print(name)
```

### setDefaultName()

```text
def setDefaultName(self, name: str) -> None:
```

Selecciona un nombre registrado o lanza `ConnectionNotFoundException`. Cambia futuras operaciones sin selección explícita, pero no builders que ya fijaron conexión.

Usa un proceso de prueba con una sola tarea y la conexión de informes registrada.

```python
previous = manager.getDefaultName()
try:
    manager.setDefaultName("reporting")
    print(manager.connection().getName())  # reporting
finally:
    manager.setDefaultName(previous)
```

### configFor()

```text
def configFor(self, name: str | None = None) -> dict[str, Any]:
```

Devuelve el diccionario registrado, no una copia. Nombre desconocido: `ConnectionNotFoundException`. Copia con `dict(...)` antes de personalizar. Puede incluir contraseñas: no lo expongas al cliente.

```python
settings = dict(manager.configFor("reporting"))
print(settings["driver"])
```

### disconnect()

```text
async def disconnect(self, name: str | None = None) -> None:
```

Un nombre elimina y cierra esa instancia en caché; si no está en caché, no hace nada. `None` vacía la caché e intenta cerrar todas las conexiones, aunque falle una anterior. La cancelación tiene prioridad; en otro caso propaga el primer fallo y reporta los secundarios centralmente. La configuración permanece registrada. Cierra durante el apagado o una reconfiguración controlada, no tras cada petición.

```python
if manager.hasConnection("sample_notes"):
    await manager.disconnect("sample_notes")
```

## Inyección por constructor y método


`IConnection` representa una conexión concreta; no tiene un binding automático único para elegir arbitrariamente un nombre. Inyecta el gestor o registra un binding propio.

Para cambiar una configuración cacheada utiliza `await manager.disconnect(name)` antes de resolver otra vez. Una referencia anterior a `Connection` puede reconstruir el engine con sus ajustes antiguos: cambiar el registro no actualiza referencias existentes. No desconectes un servicio compartido mientras otras tareas lo usan.


## Comprobación CLI opcional de conexiones

**Comprobación aislada opcional.** Este comando y su helper solo reproducen los datos de referencia. Las operaciones anteriores se usan directamente desde tus servicios, con su conexión actual. No cambies la conexión predeterminada, ejecutes migraciones de negocio ni prepares otro proyecto para esta comprobación.

Empieza con [la aplicación actual](/es/database#database-demo). Guarda el módulo completo siguiente en `app/console/commands/connection_demo_command.py`, creando los directorios necesarios. Utiliza archivos SQLite temporales, no requiere migraciones ni servidor externo y conserva la conexión predeterminada de la aplicación.

```python
"""Check named database connections in an isolated application command."""

from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.console.base import BaseCommand
from orionis.database.contracts import IConnectionManager
from orionis.foundation.config.database import SQLite
from orionis.support.facades import DB


class ConnectionDemoCommand(BaseCommand):
    """Demonstrate registration, selection and controlled reconfiguration."""

    signature: str = "database:connections-demo"
    description: str = "Check isolated SQLite connection names."
    timestamps: bool = False

    async def handle(self, manager: IConnectionManager) -> int:
        """Check two temporary stores without changing the application's default.

        Parameters
        ----------
        manager : IConnectionManager
            Shared connection registry supplied by the container.

        Returns
        -------
        int
            Zero when every demonstrated behavior matches its contract.
        """
        names = ("docs_primary", "docs_reporting")
        if any(manager.hasConnection(name) for name in names):
            message = "The demonstration connection names are already registered"
            raise RuntimeError(
                message,
            )
        checks: dict[str, bool] = {}
        default = manager.getDefaultName()
        with TemporaryDirectory(prefix="orionis-connections-") as directory:
            try:
                for name, value in zip(names, ("primary", "reporting"), strict=True):
                    settings = SQLite(database=str(Path(directory) / f"{name}.sqlite"))
                    manager.addConnection(name, settings.toDict())
                    connection = manager.connection(name)
                    await connection.statement(
                        "CREATE TABLE notes (body TEXT NOT NULL)",
                    )
                    await connection.execute(
                        "INSERT INTO notes (body) VALUES (:body)",
                        {"body": value},
                    )
                first = manager.connection(names[0])
                checks["cached object"] = first is manager.connection(names[0])
                rows = await DB.select("SELECT body FROM notes", name=names[1])
                checks["raw selection"] = rows == [{"body": "reporting"}]
                row = await DB.connection(names[0]).table("notes").first()
                checks["gateway selection"] = (
                    row is not None and row["body"] == "primary"
                )
                row = await DB.table("notes", connection=names[1]).first()
                checks["builder selection"] = (
                    row is not None and row["body"] == "reporting"
                )
                replacement = SQLite(
                    database=str(Path(directory) / "replacement.sqlite"),
                )
                manager.addConnection(names[0], replacement.toDict())
                checks["replacement retains cached object"] = (
                    manager.connection(names[0]) is first
                )
                await manager.disconnect(names[0])
                checks["disconnect retains registration"] = manager.hasConnection(
                    names[0],
                )
                checks["resolve after disconnect"] = (
                    manager.connection(names[0]) is not first
                )
                checks["default unchanged"] = manager.getDefaultName() == default
            finally:
                for name in names:
                    await manager.disconnect(name)
        for label, passed in checks.items():
            self.writeLine(f"{label}: {'OK' if passed else 'FAILED'}")
        return 0 if all(checks.values()) else 1
```

```shell
uv run orionis database:connections-demo
```

Las ocho líneas deben acabar en `OK`: cached object, raw selection, gateway selection, builder selection, replacement retains cached object, disconnect retains registration, resolve after disconnect y default unchanged. Cada ejecución crea y elimina sus propios archivos temporales; no muestra datos de cuentas ni credenciales.
