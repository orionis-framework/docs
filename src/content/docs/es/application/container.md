---
title: "Contenedor de servicios"
description: "Contratos, inyección por constructor y por método, ciclos de vida y resolución de servicios en la aplicación Orionis existente."
editUrl: true
lastUpdated: false
---

El contenedor construye los objetos de la aplicación y conecta sus dependencias. Un controlador puede solicitar un servicio mediante una anotación de tipo; un proveedor registra qué implementación corresponde a ese contrato y cuánto tiempo debe reutilizarse.

`Application` extiende `Container`, e `IApplication` extiende `IContainer`. Cuando recibes `app: IApplication`, utilizas tanto las funciones de la aplicación como los mismos bindings que registraron sus proveedores. El código habitual de la aplicación utiliza esa instancia existente.

La aplicación nativa registra `IApplication`. Si una función auxiliar recibe `IContainer`, entrégale esa aplicación o utiliza `container: IContainer = app` como anotación local más específica. Heredar la interfaz no crea un registro automático para `IContainer`.

## Del contrato al consumidor

Este ejemplo puede guardarse en `app/services/container_greetings.py`:

```python
"""Define the greeting contract and its consumer."""

from abc import ABC, abstractmethod


class IGreeter(ABC):
    """Define the greeting contract."""

    @abstractmethod
    def greet(self, name: str) -> str:
        """Return a greeting for the supplied name.

        Parameters
        ----------
        name : str
            Name to include in the greeting.

        Returns
        -------
        str
            Greeting containing the supplied name.

        Raises
        ------
        NotImplementedError
            Require a concrete implementation of this contract.
        """
        raise NotImplementedError


class Greeter(IGreeter):
    """Produce greetings for the example consumer."""

    def greet(self, name: str) -> str:
        """Return a greeting for the supplied name.

        Parameters
        ----------
        name : str
            Name to include in the greeting.

        Returns
        -------
        str
            Greeting containing the supplied name.
        """
        return f"Hello, {name}!"


class WelcomeService:
    """Compose a message using the injected greeting contract."""

    def __init__(self, greeter: IGreeter) -> None:
        """Initialize the service with its dependencies.

        Parameters
        ----------
        greeter : IGreeter
            Greeting implementation resolved from its contract.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """
        self._greeter = greeter

    def message(self, name: str) -> str:
        """Return the greeting produced by the registered service.

        Parameters
        ----------
        name : str
            Name to include in the greeting.

        Returns
        -------
        str
            Message returned by the greeting service.
        """
        return self._greeter.greet(name)
```

Registra la implementación en `app/providers/container_greeting_provider.py`:

```python
"""Register the greeting service in the existing application."""

from app.services.container_greetings import Greeter, IGreeter
from orionis.container.providers import ServiceProvider


class GreetingProvider(ServiceProvider):
    """Register the greeting contract as a singleton."""

    def register(self) -> None:
        """Register the example service bindings.

        Returns
        -------
        None
            Complete the operation without returning a value.
        """
        self.app.singleton(IGreeter, Greeter)
```

Configura o descubre este proveedor según la [guía de proveedores](/es/application/container/providers). Guarda el consumidor siguiente como `app/console/commands/container_greet_command.py`. Recibe el servicio mediante la aplicación existente:

```python
"""Print a greeting through the native application console."""

from app.services.container_greetings import WelcomeService
from orionis.console.base import BaseCommand


class ContainerGreetCommand(BaseCommand):
    """Print a greeting using an automatically constructed consumer."""

    signature = "docs:container-greet"
    description = "Check constructor injection."
    timestamps = False

    async def handle(self, welcome: WelcomeService) -> int:
        """Print the greeting returned by the injected service.

        Parameters
        ----------
        welcome : WelcomeService
            Consumer constructed by the existing application container.

        Returns
        -------
        int
            Zero after printing the greeting.
        """
        self.writeLine(welcome.message("Orionis"))
        return 0
```

Ejecuta `uv run orionis docs:container-greet` desde la raíz de la aplicación; imprime `Hello, Orionis!`. Reactor selecciona el comando e inyecta sus dependencias. El framework construye `WelcomeService`, resuelve su contrato `IGreeter` y reutiliza el `Greeter` singleton. La clase concreta `WelcomeService` no necesita un binding para autoconstruirse.

```mermaid
flowchart TD
    A[El framework invoca una acción] --> B[Conserva los argumentos explícitos]
    B --> C[Inspecciona los parámetros que faltan]
    C --> D[WelcomeService: clase concreta sin binding]
    D --> E[Construye sus dependencias]
    E --> F[IGreeter: binding singleton a Greeter]
    F --> G[Reutiliza o construye Greeter]
    G --> H[Construye WelcomeService y ejecuta la acción]
```

La inyección se produce cuando el contenedor construye o invoca el componente. Una llamada Python directa a `ContainerGreetCommand().handle(...)` requiere que proporciones sus argumentos. El runtime nativo administra el arranque, el event loop y el cierre. Con las rutas predeterminadas, los proveedores y comandos definidos en estos archivos se descubren automáticamente; conserva el bootstrap existente del proyecto.

## Elegir el ciclo de vida

| Registro | Creación y reutilización | Uso habitual |
|---|---|---|
| `transient(contrato, clase)` | Una instancia nueva en cada `make()`. | Servicios sin identidad compartida. |
| `singleton(contrato, clase)` | Una instancia por contenedor, creada al resolverla por primera vez. | Servicios que pueden reutilizarse durante la vida del proceso. |
| `scoped(contrato, clase)` | Una instancia por scope activo. | Estado de la solicitud o de un comando. |
| `instance(contrato, objeto)` | Publica un objeto ya creado en el scope activo; fuera de él, globalmente. | Adaptadores o recursos que ya inicializaste. |

Un singleton se comparte en el proceso que posee el contenedor. Otros workers, servidores o tareas de Fargate tienen sus propias instancias. La caché JSON de la aplicación contiene metadatos de bootstrap, no los objetos del contenedor.

```python
class Report:
    def label(self) -> str:
        return "daily"


def register_reports(app):
    app.transient(Report, Report)


async def compare(app):
    first = await app.make(Report)
    second = await app.make(Report)
    return first is second


def register_workspace(app, settings_type, settings, context_type):
    app.instance(settings_type, settings)
    app.scoped(context_type, context_type)
```

## Resolver e invocar

| Operación | Propósito |
|---|---|
| `await app.make(contrato_o_alias)` | Resolver un registro respetando su ciclo de vida; una clase concreta sin registro puede autoconstruirse. |
| `await app.build(Clase)` | Crear una instancia nueva de esa clase e inyectar su constructor. |
| `await app.invoke(función, ...)` | Inyectar y ejecutar una función síncrona o asíncrona. |
| `await app.call(objeto, "método", ...)` | Inyectar y ejecutar un método de un objeto existente. |

`build()` construye el tipo recibido aunque ese tipo tenga un registro singleton. Para recuperar la instancia compartida, utiliza `make()`.

```python
class Report:
    def label(self) -> str:
        return "daily"


async def inspect_report(app):
    report = await app.build(Report)
    direct = await app.invoke(report.label)
    return direct, await app.call(report, "label")
```

## Recorrido de la guía

- [Registrar e invocar servicios](/es/application/container/bindings-and-invocation): API completa de `IContainer`, argumentos, clases y funciones.
- [Proveedores y fachadas](/es/application/container/providers): publicación de servicios y acceso mediante fachadas.
- [Scopes, aislamiento y concurrencia](/es/application/container/scopes-and-concurrency): ámbitos HTTP y CLI, tareas hijas y cierre de recursos.

Consulta [Aplicación y contenedor](/es/application) para el bootstrap y el ciclo de vida de `IApplication`, y [Schemas y validación](/es/validation) para los payloads tipados.
