---
title: "Entorno"
description: "Consume los ajustes actuales desde servicios y amplía la configuración de entorno solo cuando sea necesario."
editUrl: true
lastUpdated: false
---

El componente de entorno interpreta valores de `.env` y del proceso para construir la configuración de la aplicación. Por ejemplo, `REPORTS_LIMIT=int:100` puede convertirse en el entero que limita un informe, en lugar de repetirse como un valor fijo en cada servicio.

Esta guía trabaja con **tu aplicación existente y Python 3.14 o posterior**. Ejecuta los comandos desde su raíz, donde están `pyproject.toml` y `bootstrap/app.py`. Conserva su entorno, dependencias, `APP_KEY`, bootstrap y configuración actual. Empieza consumiendo los ajustes ya resueltos por esta aplicación. Añadir una sección personalizada, variables o un comando de diagnóstico es opcional.

## De `.env` a la configuración

```mermaid
flowchart LR
    accTitle: De variables de entorno a ajustes de la aplicación
    A[Archivo .env seleccionado] -->|carga| B[Entorno del proceso]
    A --> F[Instantánea de archivo: Env.all]
    B --> C[Env.get o env en config/*.py]
    C --> D[Configuración resuelta y validada]
    D --> E[IApplication.config en servicios y comandos]
```

Hay tres lecturas con responsabilidades distintas:

| API | Qué consulta | Uso habitual |
| --- | --- | --- |
| `Env.get(key, default)` o `env(key, default)` | El valor actual de esa clave en el proceso, interpretado por Orionis. | Resolver entradas al construir `config/*.py`. |
| `Env.all()` | La instantánea en memoria del archivo seleccionado, con sus valores interpretados. | Operaciones de diagnóstico controladas sobre el archivo. |
| `app.config("section.field")` | La configuración de esta aplicación, ya resuelta durante el arranque o restaurada de su snapshot. | Consumir ajustes desde controladores, comandos, jobs y servicios. |

Para los ajustes de un servicio, lee el entorno en `config/` y consume `app.config()` durante la ejecución. Así mantienes una fuente de configuración coherente con el bootstrap compilado. La API `Env` también está disponible durante el runtime para operaciones explícitas sobre el entorno; utilizarla no actualiza por sí mismo los servicios. La [referencia de operaciones](/es/environment/operations-and-reference) muestra ese uso y sus límites.

<a id="environment-service"></a>

## Leer los ajustes existentes desde un servicio

La aplicación ya resuelve `app.name`, `app.locale` y `app.timezone`. Este servicio de informes consume esos ajustes sin editar `.env` ni añadir un archivo de configuración. Guarda los siguientes módulos con nombres disponibles y adapta sus imports si es necesario:

```python title="app/services/report_context_service.py"
"""Build report metadata using the existing application settings."""

from orionis.foundation.contracts.application import IApplication


class ReportContextService:
    """Select public settings already resolved by the application."""

    def __init__(self, app: IApplication) -> None:
        """Retain the application supplied by the container.

        Parameters
        ----------
        app : IApplication
            Existing application serving this operation.

        Returns
        -------
        None
            Store the current configuration owner.
        """
        self.app = app

    def describe(self) -> dict[str, str]:
        """Build the locale and timezone context for an application report.

        Returns
        -------
        dict[str, str]
            Selected public application settings without credentials.
        """
        return {
            "application": str(self.app.config("app.name")),
            "locale": str(self.app.config("app.locale")),
            "timezone": str(self.app.config("app.timezone")),
        }
```

```python title="app/http/controllers/report_context_controller.py"
"""Expose report context through the existing HTTP application."""

from app.services.report_context_service import ReportContextService
from orionis.http import JSONResponse


class ReportContextController:
    """Read configuration through an injected application service."""

    async def show(self, service: ReportContextService) -> JSONResponse:
        """Return the selected report settings.

        Parameters
        ----------
        service : ReportContextService
            Service constructed by the existing request container.

        Returns
        -------
        JSONResponse
            Selected public settings from this deployment.
        """
        return JSONResponse(service.describe())
```

Añade la acción a un archivo de rutas API **ya registrado** en esta aplicación, conservando sus grupos y controles de acceso:

```python title="routes/api.py"
"""Register the report context action in the current route file."""

from app.http.controllers.report_context_controller import ReportContextController
from orionis.support.facades import Route

Route.get("/reports/context", [ReportContextController, "show"])
```

Consulta la acción utilizando el servidor, URL, prefijo de rutas y autorización actuales. La salida refleja los ajustes de este despliegue; no presupone un nombre, locale o zona horaria concretos. El contenedor de la petición construye ambas clases concretas e inyecta `IApplication`; no requiere reemplazar proveedores ni bootstrap. No expongas configuración arbitraria ni secretos desde un endpoint.

<a id="reports-example"></a>

## Opcional: definir una sección de informes

El resto explica cómo añadir **nuevos ajustes de aplicación**, solo si esa es la funcionalidad que estás implementando. No es un requisito para el servicio anterior. Reutiliza una sección equivalente existente cuando la tengas.

## 1. Define las variables

Después de añadir el módulo opcional `config/reports.py` mostrado abajo, sus valores predeterminados son límite `100` y función desactivada (`False`) cuando faltan las variables correspondientes. La ausencia de una sección no instala esos valores por sí sola. Para personalizarlos, añade **solo estas claves** al `.env` existente de la raíz, sin reemplazar su contenido:

```dotenv
REPORTS_LIMIT=int:100
REPORTS_ENABLED=bool:on
```

Con esas entradas la configuración será `100` y `True`. Los nombres usados con la API deben cumplir `[A-Z][A-Z0-9_]*`: `REPORTS_LIMIT` es válido; `reports_limit`, `1REPORT` y `REPORTS-LIMIT` no lo son. `int:` y `bool:` pertenecen al valor.

Documenta las nuevas claves con valores ficticios en el archivo de referencia que ya utiliza el proyecto: `.env.reference` en el esqueleto estándar, o `.env.example` si tu aplicación usa ese nombre. El `.env` de cada despliegue puede contener secretos: mantenlo fuera de Git y evita imprimirlo completo. Orionis incluye `python-dotenv`; esta función no requiere instalar otra dependencia.

## 2. Lee los valores desde `config/`

La importación pública es `from orionis.environment import Env, env`. Ambas formas realizan la misma lectura: `env()` delega en `Env.get()`.

Añade este módulo completo como `config/reports.py`, o en la ruta `config` que tenga registrada tu aplicación. Si ya existe una sección con ese nombre, integra sus campos conservando la configuración previa, o elige otro nombre y ajusta los consumidores:

```python
# ruff: noqa: FBT003, PLR2004
# Preserve positional values in the documented config and environment APIs.
# Keep expected fixture values visible in documentation assertions.
"""Resolve and validate the application's report settings."""

from dataclasses import dataclass, field

from orionis.environment import Env, env


@dataclass(frozen=True, kw_only=True)
class Reports:
    """Define the report limits consumed by application services."""

    limit: int = field(default_factory=lambda: Env.get("REPORTS_LIMIT", 100))
    enabled: bool = field(default_factory=lambda: env("REPORTS_ENABLED", False))

    def __post_init__(self) -> None:
        """Reject invalid types and limits before publishing configuration.

        Returns
        -------
        None
            Keep the validated immutable settings.

        Raises
        ------
        TypeError
            If the limit is not an integer or enabled is not a boolean.
        ValueError
            If the limit is outside 1 through 1000.
        """
        if type(self.limit) is not int:
            message = "REPORTS_LIMIT must resolve to an integer."
            raise TypeError(message)
        if not 1 <= self.limit <= 1000:
            message = "REPORTS_LIMIT must be between 1 and 1000."
            raise ValueError(message)
        if type(self.enabled) is not bool:
            message = "REPORTS_ENABLED must resolve to a boolean."
            raise TypeError(message)
```

Orionis descubre las dataclasses congeladas declaradas en los módulos de configuración y las construye sin argumentos. Mantén una dataclass por sección, con valores predeterminados para sus campos. El nombre del módulo determina la sección: `reports.py` produce `reports.limit` y `reports.enabled`. Los campos se convierten en un diccionario; `app.config()` no devuelve la instancia `Reports`.

`default_factory` aplaza la lectura hasta construir la instancia. La anotación `int` o `bool` **no valida ni convierte por sí sola**: `Env` interpreta el valor y `__post_init__()` valida las reglas de esta sección propia. Se rechaza `bool` como límite aunque Python lo considere un subtipo de `int`. No se ocultan valores inválidos sustituyéndolos por defaults.

Un default solo cubre una clave ausente. `REPORTS_LIMIT=` o `REPORTS_LIMIT=null` resuelven a `None` y este ejemplo los rechaza. `REPORTS_LIMIT=int:many` falla al convertirlo. Consulta [configuración tipada](/es/environment/typed-configuration) para los diez prefijos, valores vacíos, colecciones, rutas y Base64.

<a id="3-consume-la-configuración-resuelta"></a>

## 3. Inspeccionar opcionalmente la sección con un comando

Guarda este comando completo como `app/console/commands/environment_report_command.py`, bajo el directorio de comandos configurado. Si necesitas habilitar ese contexto, consulta [bootstrap:console](/es/console/built-in-bootstrap#command-bootstrap-console) y conserva las registraciones actuales:

```python
"""Inspect selected report settings from the existing application's CLI."""

from json import dumps

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class EnvironmentReportCommand(BaseCommand):
    """Print only the two non-secret report settings."""

    signature: str = "docs:environment-report"
    description: str = "Show the resolved report configuration."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Read report settings from the application configuration.

        Parameters
        ----------
        app : IApplication
            Existing application injected by the console dispatcher.

        Returns
        -------
        int
            Zero after displaying the selected report settings.
        """
        settings = {
            "limit": app.config("reports.limit"),
            "enabled": app.config("reports.enabled"),
        }
        self.writeLine(dumps(settings, sort_keys=True))
        return 0
```

```shell
uv run orionis docs:environment-report
```

Sin las dos variables del ejemplo, imprime `{"enabled": false, "limit": 100}`; con el fragmento `.env` anterior imprime `{"enabled": true, "limit": 100}`. El comando recibe `IApplication` mediante inyección y selecciona solo dos ajustes no sensibles. No accede a `Env`, no muestra credenciales y no genera un informe de negocio. El mismo patrón de lectura sirve dentro de un controlador o job inyectado.

Abre un proceso nuevo después de añadir el módulo o editar sus entradas. Si la aplicación usa configuración compilada, revisa sus rutas de invalidación; los cambios deben participar en el fingerprint para que se reconstruya el snapshot. La [guía de compilación](/es/environment/compiled-configuration) explica la diferencia entre cambios en archivos y variables externas del proceso.

<a id="prueba-el-ejemplo-en-la-aplicación"></a>

## Opcional: probar la sección y el comando de diagnóstico

Solo después de añadir la sección `Reports` y su comando de diagnóstico opcionales, guarda `tests/environment_docs/test_reports_config.py` con este contenido. Comprueba la configuración real sin asumir los valores de otro despliegue ni modificar su `.env`:

```python
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
# Keep the framework's native TestCase exception assertions.
"""Verify report configuration through the application's native runner."""

from contextlib import redirect_stdout
from io import StringIO
from json import loads

from config.reports import Reports
from orionis.console.core.contracts.reactor import IReactor
from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


class TestReportsConfiguration(TestCase):
    """Verify typed settings, validation and the registered consumer."""

    def testResolvedSettings(self, app: IApplication) -> None:
        """Inspect only the report section resolved by bootstrap.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native runner.

        Returns
        -------
        None
            Assert actual types and the configured report range.
        """
        limit = app.config("reports.limit")
        self.assertIs(type(limit), int)
        self.assertGreaterEqual(limit, 1)
        self.assertLessEqual(limit, 1000)
        self.assertIs(type(app.config("reports.enabled")), bool)

    def testRejectedSettings(self) -> None:
        """Reject invalid custom settings without changing the environment.

        Returns
        -------
        None
            Assert both type validation and the allowed numeric range.
        """
        with self.assertRaises(TypeError):
            Reports(limit=True, enabled=False)
        with self.assertRaises(ValueError):
            Reports(limit=0, enabled=False)
        with self.assertRaises(TypeError):
            Reports(limit=100, enabled="on")

    async def testConsumer(self, app: IApplication, reactor: IReactor) -> None:
        """Dispatch the command against the current resolved configuration.

        Parameters
        ----------
        app : IApplication
            Existing application supplying the expected report section.
        reactor : IReactor
            Dispatcher using the application's command registry.

        Returns
        -------
        None
            Assert the exit code and the two selected JSON fields.
        """
        output = StringIO()
        with redirect_stdout(output):
            status = await reactor.call("docs:environment-report")
        self.assertEqual(status, 0)
        self.assertEqual(loads(output.getvalue()), {
            "limit": app.config("reports.limit"),
            "enabled": app.config("reports.enabled"),
        })
```

```shell
uv run orionis tests --start-dir tests/environment_docs/test_reports_config.py --no-panel
```

El runner nativo inicia el contexto del proyecto e inyecta sus servicios. Si tu aplicación define su propia firma `tests`, usa `uv run orionis test` con las mismas opciones. No necesitas construir otra `Application` ni gestionar su event loop.

## Cómo se selecciona y carga `.env`

La primera construcción correcta de `DotEnv`, incluida una llamada a la fachada, selecciona un archivo para todo el proceso:

1. Por defecto resuelve `.env` en el directorio de trabajo de ese momento. Por eso el CLI se ejecuta desde la raíz de la aplicación.
2. Si falta el archivo, intenta crearlo vacío; su carpeta debe existir y permitir escritura.
3. Carga las asignaciones en el proceso, sobrescribiendo claves que ya estaban definidas. Si existe el mismo nombre en el sistema y en el archivo, **prevalece la asignación del `.env`**.
4. Conserva otra instantánea para `Env.all()`. `Env.get()` consulta el proceso en cada lectura.

Una variable definida solo por el sistema también se puede leer. Los detalles de interpolación `${NAME}`, entradas sin `=`, `PYTHON_DOTENV_DISABLED`, escritura y recarga están en [operaciones](/es/environment/operations-and-reference). Cambiar de directorio o llamar después a `DotEnv(otra_ruta)` no cambia el archivo ya seleccionado. No intentes redirigir el singleton de una aplicación activa para probar otro archivo.

```python
from orionis.environment import Env

def reload_in_maintenance():
    if Env.reload():
        return Env.get("REPORT_LIMIT", 25)
    return None
```

## Valores predeterminados y cambios

El segundo argumento de `Env.get()` o `env()` se devuelve sin convertir únicamente cuando la clave está ausente. Una entrada vacía o nula puede devolver `None`; un valor tipado inválido lanza su error. Para conservar texto que parece un literal, usa `str:`, por ejemplo `str:false` o `str:007`.

Editar `.env`, utilizar `Env.set()` o llamar a `Env.reload()` no reconstruye automáticamente `app.config()` ni los servicios que ya capturaron sus opciones. Cambiar `app.config()` tampoco persiste en `.env` ni modifica todas las instancias existentes. Para desplegar ajustes nuevos, sigue la invalidación y reinicia los procesos que los consumen.

```python
from orionis.environment import Env

key = "DOCS_REPORT_LIMIT"
if Env.get(key) is None:
    try:
        Env.set(key, 50, "int", only_os=True)
        print(Env.get(key), key in Env.all())
    finally:
        Env.unset(key, only_os=True)
```

## Continúa con la guía

- [Variables y configuración tipada](/es/environment/typed-configuration): inferencia, diez prefijos y validación de los valores.
- [Compilación y persistencia](/es/environment/compiled-configuration): bootstrap existente, snapshots e invalidación.
- [Operaciones y referencia](/es/environment/operations-and-reference): lecturas, mutaciones, archivo, recarga y claves.
