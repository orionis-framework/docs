---
title: "Configuración tipada y valores en ejecución"
description: "Comprende la precedencia de configuración, las entidades tipadas y sus validadores, y consulta los ajustes desde IApplication."
editUrl: true
lastUpdated: false
---

Los archivos de `config/` describen cómo funciona cada instalación de la aplicación: conexiones, drivers, límites, cookies, correo y demás servicios. Resuelve aquí las variables de despliegue con `Env` o `env()`. Los servicios consumen opciones resueltas mediante una `IApplication` inyectada y `app.config(...)`. El código operativo puede usar `Env` explícitamente cuando necesita el estado del proceso o dotenv; eso no actualiza automáticamente la configuración de la aplicación.

La guía de [Entorno](/es/environment) explica `.env`, sus tipos y la persistencia JSON. Aquí se documentan la composición de configuración, las entidades nativas y los validadores que puedes reutilizar en archivos propios.

<a id="configuration-merge"></a>
## Cómo se construye la configuración

```mermaid
flowchart TD
    A["Campos withConfig pendientes"] --> C["Mezcla de primer nivel por sección"]
    B["Campos de dataclasses frozen descubiertas"] --> C
    C --> D["Construir y validar 20 entidades nativas"]
    D --> E["Congelar instantánea del bootstrap"]
    E --> F["Descongelar copia mutable de app.config"]
```

Durante un arranque en frío:

1. Los setters del bootstrap guardan campos por nombre. Otra llamada al mismo setter reemplaza todo el diccionario pendiente de esa sección.
2. Foundation descubre dataclasses congeladas declaradas localmente en el directorio `config` configurado. Las construye sin argumentos y deriva la sección del nombre de archivo sin extensión. Utiliza `toDict()` cuando existe y `dataclasses.asdict()` en caso contrario.
3. Los campos del archivo sobrescriben los programáticos en el primer nivel de cada sección. Un valor anidado coincidente se reemplaza en esa mezcla. Después, la entidad nativa puede completar o normalizar defaults internos según su esquema.
4. `get_core_config_mapping()` construye cada entidad nativa registrada con los campos efectivos, los valida y completa los omitidos, incluidas fábricas que leen el entorno. Las secciones propias pasan sin esquema nativo.
5. Foundation congela el bootstrap. `app.config()` expone de forma diferida una copia mutable independiente.

Por ejemplo, el `config/app.py` distribuido puede reemplazar `withConfigApp(debug=False)` con su valor de `APP_DEBUG`. Edita la fuente que controla el campo. Una instantánea válida restaura los ajustes efectivos sin redescubrir módulos de configuración ni repetir la validación nativa. Cambiar únicamente el entorno del proceso no la invalida. Consulta [configuración compilada](/es/environment/compiled-configuration).

```python
from orionis.environment import env
from orionis.foundation.core_config import get_core_config_mapping

name = env("APP_NAME", "Reports")
sections = get_core_config_mapping({"app": {"name": name}})
print(sections["app"]["name"])
```

<a id="configuration-validation"></a>

## Qué valida una entidad y qué hace un setter

Construir una entidad nativa ejecuta su validación y normalización. Según el campo, puede comprobar rangos, tipos estrictos, enums y la estructura de opciones anidadas. Por ejemplo:

```python
# ruff: noqa: PLR2004, S101, T201
# Keep expected fixture values visible in documentation assertions.
# Keep assertions in documentation verification commands and test helpers.
# Print the isolated configuration validation outcome.
"""Validate a native hashing option without changing application settings."""

from orionis.foundation.config.hashing import Bcrypt


settings = Bcrypt(rounds=12)
assert settings.rounds == 12

try:
    Bcrypt(rounds=32)
except ValueError:
    print("The rounds setting is outside the supported range.")
```

Los setters `withConfig...(**options)` guardan diccionarios; difieren la validación nativa hasta `create()` en frío. Las secciones nativas efectivas se validan mediante sus constructores registrados, sin construir el agregado `Configuration`. Un campo nativo inválido puede producir `TypeError` o `ValueError` antes de persistir la instantánea. Los campos públicos adicionales pueden conservarse, por lo que una opción mal escrita puede guardarse sin cambiar el comportamiento de un servicio.

Las dataclasses descubiertas se instancian realmente: si heredan de una entidad nativa y conservan su `__post_init__()`, ejecutan sus comprobaciones. Una excepción durante esa construcción se propaga como `RuntimeError` desde la carga de configuración, conservando la causa. Las anotaciones de una dataclass propia, por sí solas, no convierten ni validan todos sus campos.

`frozen=True` impide reasignar sus atributos, pero no convierte automáticamente todos los diccionarios y listas internos en estructuras inmutables. Congelar el bootstrap convierte diccionarios en mapas de solo lectura y listas/tuplas en tuplas. Descongelar la copia de ejecución convierte tanto listas como tuplas en listas. No congela ni copia profundamente cualquier objeto arbitrario. Los cambios en ejecución y el reset son locales al proceso.

<a id="configuration-sections"></a>

<a id="las-16-secciones-nativas"></a>

<a id="las-17-secciones-nativas"></a>

## Las 20 secciones nativas

Todas son opcionales al construir `Configuration`: cada una tiene una fábrica predeterminada de su entidad. Las opciones particulares, variables, drivers y restricciones se documentan en las guías del componente correspondiente.

| Sección | Entidad principal | Referencia de sus opciones |
| --- | --- | --- |
| `app` | `App` | [Identidad, entorno y clave](#configuration-app). |
| `auth` | `Auth` | [Autenticación y guards](/es/authentication/configuration-and-guards). |
| `cache` | `Cache` | [Stores y configuración de caché](/es/cache/configuration). |
| `database` | `Database` | [Conexiones de base de datos](/es/database/configuration). |
| `filesystems` | `Filesystems` | [Discos y configuración de almacenamiento](/es/storage/configuration). |
| `hashing` | `Hashing` | [Hashing y sus drivers](/es/cryptography/hashing/password-storage). |
| `http` | `HTTP` | [Middleware y políticas HTTP](/es/http/middleware), [payloads](/es/http/requests) y [WebSocket](/es/realtime/websocket). |
| `http_client` | `HttpClientConfig` | [Clientes HTTP salientes](/es/http-client/reference). |
| `inertia` | `InertiaConfig` | [Páginas, recursos y SSR](/es/inertia/configuration). |
| `logging` | `Logging` | [Canales de logging](/es/logging/writing-logs) y [rotación](/es/logging/rotation-and-lifecycle). |
| `mail` | `Mail` | [Mailers y contenido de correo](/es/mail/configuration). |
| `mcp` | `McpConfig` | [Transporte y configuración MCP](/es/mcp/stdio-and-configuration). |
| `openapi` | `OpenAPIConfig` | [Metadatos de la API y versiones de esquema](/es/openapi/configuration). |
| `queue` | `Queue` | [Conexiones, workers y persistencia de colas](/es/queues/configuration). |
| `realtime` | `RealtimeConfig` | [Límites de mensajes e invocaciones](/es/realtime/protocol-and-streaming). |
| `scheduler` | `Scheduler` | [Programación y persistencia](/es/console/scheduler-configuration). |
| `session` | `Session` | [Duración, almacenamiento y cookies](/es/sessions/configuration-and-security). |
| `testing` | `Testing` | [Ejecución y configuración de pruebas](/es/testing/writing-and-running-tests). |
| `vite` | `ViteConfig` | [Recursos de Jinja y manifiesto de Vite](/es/views/vite). |
| `view` | `View` | [Motor de vistas y extensiones](/es/views/configuration-and-cache). |

La presencia de una sección no registra rutas. Habilita las páginas con `withRouting(inertia=...)` y la referencia opcional con `withRouting(docs=...)`. Al construir una configuración, el núcleo proporciona las 20 secciones, incluidos los valores predeterminados de los archivos ausentes en el proyecto.

<a id="configuration-container"></a>

## `Configuration`: reunir entidades o diccionarios

La clase `orionis.foundation.config.startup.Configuration` es una dataclass congelada con argumentos únicamente por nombre. Acepta, para cada sección de la tabla, **su entidad correspondiente o un `dict`**. No acepta `None` como sustituto de una sección; si omites el argumento, construye su valor predeterminado.

Cuando recibe un diccionario, construye `Entidad(**opciones)` y ejecuta sus validaciones. Cuando recibe una instancia del tipo esperado, la conserva; un tipo distinto produce `TypeError`. Las entidades nativas de sección aceptan atributos públicos adicionales por palabra clave. Los nombres deben ser identificadores válidos y deben evitar palabras reservadas de Python, nombres privados y miembros de la clase. La serialización conserva estos atributos. Cada servicio lee sus propias opciones, por lo que un error de escritura puede almacenarse sin modificar su comportamiento. Algunas entidades normalizan sus subestructuras a entidades y otras conservan diccionarios validados: no supongas una misma representación interna para todos los componentes.

`toDict()` se hereda de `BaseEntity` y permite obtener la representación de datos. Construir `Configuration` **no configura ni arranca automáticamente `Application`**: no existe un paso implícito que la vincule con `bootstrap/app.py`. La aplicación construye las entidades nativas registradas después de combinar setters y campos de las dataclasses descubiertas, como se explica arriba.

Los defaults pueden leer el entorno y `App` puede generar y persistir una clave ausente. Conserva la clave del proyecto y configura los archivos de la aplicación existente; un comando o servicio no necesita construir un agregado.

```python
def describe_section(section):
    return sorted(section.toDict())
```

<a id="configuration-app"></a>

## Opciones de la aplicación: `App`

Importa `App`, `Cipher` y `Environments` desde `orionis.foundation.config.app`. Los valores siguientes son los predeterminados de respaldo; el entorno leído por la entidad puede reemplazarlos.

| Campo | Tipo y predeterminado | Propósito y validación |
| --- | --- | --- |
| `name` | `str`, `"Orionis Application"` | Nombre no vacío de la aplicación. |
| `env` | `str \| Environments`, `"development"` | `development`, `testing` o `production`; se normaliza al valor de enum. |
| `debug` | `bool`, `True` | Activa el detalle de depuración; no acepta una cadena como sustituto de booleano. |
| `timezone` | `str`, `"UTC"` | Zona reconocida por `ZoneInfo`. |
| `locale` | `str`, `"en"` | Locale principal no vacío. |
| `fallback_locale` | `str`, `"en"` | Locale alternativo no vacío. |
| `language_path` | `str`, `"resources/lang/"` | Ruta de traducciones no vacía; consulta [Localización](/es/localization). |
| `cipher` | `str \| Cipher`, `"AES-256-GCM"` | Algoritmo normalizado y utilizado para validar la longitud de la clave; consulta [Cifrado](/es/cryptography/encryption). |
| `key` | `str \| bytes \| None`, `None` | Se normaliza a bytes. Admite representación `base64:`; exige la longitud exacta del cipher. Si falta, genera y persiste una clave. |
| `maintenance` | `bool`, `False` | `APP_MAINTENANCE` define el ajuste inicial. Los marcadores `down` y `up` tienen prioridad. Consulta el [estado efectivo](/es/application/api). |

`Environments` contiene `DEVELOPMENT`, `TESTING` y `PRODUCTION`. El cifrado de la aplicación admite `AES-128-GCM` y `AES-256-GCM`. Elegir un miembro CBC aquí produce `ValueError`. La normalización acepta el miembro, su nombre o su valor textual según las reglas de `normalize_enum()`.

Adapta las declaraciones de `bootstrap/app.py` antes de su paso final de creación. Conserva las rutas y opciones que ya usa el proyecto.

```python
def configure_reports(app):
    app.withConfigApp(name="Reports")
    app.withRouting(api="routes/api.py")
    app.create()
    return app.isDebug(), app.isProduction()
```

<a id="configuration-own"></a>
## Crear una sección propia

Para consumir la configuración actual desde un servicio, empieza por [el ejemplo de ajustes existentes](/es/environment#environment-service); no requiere una sección nueva. La sección sintética siguiente es un ejercicio opcional de descubrimiento y serialización. Usa las rutas de configuración y comandos de la aplicación existente; estos nombres asumen las rutas distribuidas. Guarda esta configuración sintética completa en `config/application_docs.py`. Todos los campos tienen un default porque el descubrimiento construye la clase sin argumentos. Mantén una dataclass concreta por sección y un nombre de archivo único; evita I/O de red durante su construcción.

```python
"""Declare synthetic settings for the application documentation exercise."""

from dataclasses import dataclass

from orionis.foundation.config.validation import validate_integer, validate_string


@dataclass(frozen=True, kw_only=True)
class ApplicationDocs:
    """Define the defaults owned by this exercise."""

    label: str = "Application settings demo"
    receipt_limit: int = 100
    targets: tuple[str, ...] = ("summary", "daily")

    def __post_init__(self) -> None:
        """Validate the application-specific scalar options.

        Returns
        -------
        None
            Retain the validated configuration fields.
        """
        validate_string(self.label, "label")
        validate_integer(self.receipt_limit, "receipt_limit", minimum=1)
```

El ejemplo solo controla la sección `application_docs`. Consulta un servicio basado en variables en [configuración de reportes](/es/environment#reports-example). Conserva los secretos de despliegue en su fuente segura existente.

Guarda `app/console/commands/application_settings_command.py`. El runner nativo descubre subclases de `BaseCommand` en el directorio configurado, inyecta la aplicación existente y controla el arranque y cierre del CLI.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in documentation assertions.
# Keep assertions in documentation verification commands and test helpers.
"""Inspect synthetic settings through the application's native command runner."""

from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class ApplicationSettingsCommand(BaseCommand):
    """Read and reset the settings owned by this exercise."""

    signature: str = "docs:application-settings"
    description: str = "Check application configuration reads, writes and reset."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Check the runtime copy and restore its bootstrap values.

        Parameters
        ----------
        app : IApplication
            Existing application injected by Reactor.

        Returns
        -------
        int
            Zero after verifying the synthetic settings and reset behavior.
        """
        assert app.config("application_docs.label") == "Application settings demo"
        assert app.config("application_docs.targets") == ["summary", "daily"]
        previous = app.config("application_docs")
        try:
            assert app.config("application_docs.receipt_limit", 25) == 25
            assert app.config("application_docs.optional_note", None) is None
            assert app.config("application_docs.receipt_limit") == 25
        finally:
            app.resetRuntimeConfig()
        assert app.config("application_docs.receipt_limit") == 100
        assert previous["receipt_limit"] == 25
        assert previous is not app.config("application_docs")
        self.writeLine("settings: defaults, mutable copy and reset verified")
        return 0
```

Guarda `tests/application_docs/test_application_settings.py`:

```python
# ruff: noqa: FBT003, PT009
# Preserve positional values in the documented config and environment APIs.
# Keep the framework's native TestCase assertions.
"""Verify configuration through the existing application and native test runner."""

from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


class TestApplicationSettings(TestCase):
    """Check the synthetic configuration without changing deployment settings."""

    async def testResolvedDefaults(self, app: IApplication) -> None:
        """Read discovered settings from the configured application.

        Parameters
        ----------
        app : IApplication
            Existing application injected into this selected test method.

        Returns
        -------
        None
            Complete the documented assertions.
        """
        self.assertEqual(
            app.config("application_docs.label"),
            "Application settings demo",
        )
        self.assertEqual(app.config("application_docs.receipt_limit"), 100)
        self.assertEqual(app.config("application_docs.targets"), ["summary", "daily"])
        self.assertIsNone(app.config("application_docs.missing"))

    async def testRuntimeReset(self, app: IApplication) -> None:
        """Restore fresh containers after writes and direct list edits.

        Parameters
        ----------
        app : IApplication
            Existing application whose exercise settings are restored in finally.

        Returns
        -------
        None
            Complete the documented assertions.
        """
        previous = app.config("application_docs")
        try:
            self.assertEqual(app.config("application_docs.receipt_limit", 25), 25)
            self.assertIsNone(app.config("application_docs.optional_note", None))
            self.assertIn("optional_note", app.config("application_docs"))
            app.config("application_docs.targets").append("monthly")
            app.config("application_docs.state", "cold")
            self.assertIsNone(app.config("application_docs.state.ready"))
            self.assertIs(app.config("application_docs.state.ready", True), True)
        finally:
            self.assertTrue(app.resetRuntimeConfig())
        self.assertEqual(app.config("application_docs.receipt_limit"), 100)
        self.assertEqual(app.config("application_docs.targets"), ["summary", "daily"])
        self.assertNotIn("optional_note", app.config("application_docs"))
        self.assertEqual(previous["receipt_limit"], 25)
        self.assertIsNot(previous, app.config("application_docs"))
```

Ejecuta desde la raíz de la aplicación existente tras crear los archivos:

```shell
uv run --no-sync orionis docs:application-settings
uv run --no-sync orionis tests --start-dir tests/application_docs/test_application_settings.py --no-panel
```

El comando imprime `settings: defaults, mutable copy and reset verified`; ambas pruebas pasan. Si el directorio `config` no existía al registrar los inputs de compilación, añádelo a la vigilancia existente e invalida la instantánea anterior. Conserva el bootstrap y sus registros.

`config()` y la lectura de contenedores anidados exponen el mapa activo. Una clave ausente o con padre no diccionario devuelve `None`; escribir devuelve el valor suministrado, incluso `None` explícito, y reemplaza padres escalares por diccionarios. `resetRuntimeConfig()` devuelve `True` y reemplaza el mapa por una copia descongelada nueva; las referencias anteriores al reset conservan sus valores previos. Estas operaciones no escriben archivos, no cambian la instantánea ni reconstruyen servicios que ya capturaron sus ajustes.

`isDebug()` e `isProduction()` conservan flags de creación. `config("app.timezone", zone)` valida y aplica una zona IANA activa; un valor inválido produce `ValueError` antes de guardarse. El reset reaplica la zona del bootstrap. Prefiere estas APIs soportadas para modificar opciones globales de la aplicación.

<a id="configuration-validation-helpers"></a>

## Validadores reutilizables de configuración

Estas funciones están en `orionis.foundation.config.validation`. Validan opciones de configuración; no sustituyen los [schemas de payloads](/es/validation). Las funciones `validate_*` devuelven `None` al aceptar el valor y no lo convierten; `normalize_enum()` y `copy_string_list()` sí devuelven un resultado.

<a id="configuration-validate-integer"></a>

### Enteros, cadenas y booleanos

```text
validate_integer(value: object, name: str, *, minimum: int = 0, maximum: int | None = None) -> None
validate_string(value: object, name: str, *, allow_empty: bool = False) -> None
validate_boolean(value: object, name: str) -> None
```

`validate_integer()` exige `int` y rechaza `bool`; sus límites son inclusivos. `validate_string()` exige `str` y rechaza texto vacío o compuesto solo por espacios salvo `allow_empty=True`. `validate_boolean()` exige un booleano real, sin convertir `1` o `"true"`. Un tipo incorrecto produce `TypeError`; un valor fuera de rango o una cadena vacía no permitida produce `ValueError`.

```python
# ruff: noqa: FBT003
# Preserve positional values in the documented config and environment APIs.
"""Validate scalar configuration options."""

from orionis.foundation.config.validation import (
    validate_boolean,
    validate_integer,
    validate_string,
)


validate_integer(25, "page_size", minimum=1, maximum=100)
validate_string("reports", "name")
validate_string("", "optional_label", allow_empty=True)
validate_boolean(False, "enabled")
```

<a id="configuration-normalize-enum"></a>
<a id="configuration-copy-string-list"></a>

### Enums y listas de cadenas

```text
normalize_enum(value: object, enum_type: type[Enum], name: str) -> object
copy_string_list(value: object, name: str) -> list[str]
```

`normalize_enum()` acepta un miembro del enum o una cadena con el nombre o valor de un miembro, ignorando mayúsculas y espacios exteriores. Devuelve su `.value`. Un tipo inadecuado produce `TypeError` y una cadena desconocida, `ValueError`.

`copy_string_list()` exige una lista, no una tupla; valida que todos sus elementos sean cadenas no vacías y devuelve una copia independiente. Conserva el contenido y el orden; no recorta ni transforma las cadenas.

```python
# ruff: noqa: S101
# Keep assertions in documentation verification commands and test helpers.
"""Normalize an environment and copy string options."""

from orionis.foundation.config.app import Environments
from orionis.foundation.config.validation import copy_string_list, normalize_enum


assert normalize_enum(" PRODUCTION ", Environments, "env") == "production"
original = ["api", "reports"]
copied = copy_string_list(original, "channels")
assert copied == original
assert copied is not original
```

<a id="configuration-validate-cookie-name"></a>
<a id="configuration-validate-name"></a>

### Nombres de cookies e identificadores

```text
validate_cookie_name(value: object, name: str) -> None
validate_name(value: object, name: str, *, table: bool = False) -> None
```

El primero comprueba el nombre con el serializador de cookies HTTP. El segundo acepta identificadores de 1 a 128 caracteres que comienzan con un carácter alfanumérico y continúan con letras ASCII, números, `_`, `.` o `-`. Con `table=True` aplica `[A-Za-z_]\w*` en ASCII para un nombre de tabla no cualificado. No añade comillas SQL ni valida datos de una consulta.

```python
"""Validate cookie and database table identifiers."""

from orionis.foundation.config.validation import validate_cookie_name, validate_name


validate_cookie_name("orionis_session", "cookie")
validate_name("reports-primary", "connection")
validate_name("job_results", "table", table=True)
```

Ambas funciones rechazan tipos no textuales con `TypeError` y nombres inválidos con `ValueError`.

<a id="configuration-validate-seconds"></a>
<a id="configuration-validate-driver"></a>
<a id="configuration-validate-http-origin"></a>

### Duraciones, drivers de colas y orígenes HTTP

```text
validate_seconds(value: object, name: str, *, positive: bool = False) -> None
validate_driver(value: object, expected: Drivers) -> None
validate_http_origin(origin: str) -> None
validate_store_table(value: object, name: str = "table", *, optional: bool = False) -> None
validate_store_port(value: object) -> None
validate_store_db(value: object) -> None
```

`validate_seconds()` admite `int` y `float` finitos, rechaza `bool` y números negativos, y rechaza cero con `positive=True`. `validate_driver()` comprueba que un driver textual coincida exactamente con el `Drivers` esperado de **colas**; no es un validador genérico para todos los enums llamados `Drivers`.

En un almacén personalizado, `validate_store_table()` admite nombres no vacíos compuestos por letras ASCII minúsculas y guiones bajos, o `None` con `optional=True`. `validate_store_port()` acepta puertos enteros entre 1 y 65535. `validate_store_db()` acepta un índice entero no negativo. Los tres devuelven `None` si el valor es válido. Un tipo incorrecto, incluido un booleano pasado como entero, produce `TypeError`. Un valor fuera de lo admitido produce `ValueError`.

`validate_http_origin()` acepta un origen HTTP o HTTPS explícito con host y puerto válido cuando se indica. Rechaza comodines, espacios, caracteres no ASCII, credenciales, rutas, query y fragmentos. No modifica su representación; `https://app.example.test/` tiene una ruta y no equivale al origen sin `/` para este validador.

```python
"""Validate durations, a queue driver and an HTTP origin."""

from orionis.foundation.config.queue.enums import Drivers
from orionis.foundation.config.validation import (
    validate_driver,
    validate_http_origin,
    validate_seconds,
)


validate_seconds(0.5, "timeout", positive=True)
validate_driver("redis", Drivers.REDIS)
validate_http_origin("https://app.example.test:8443")
```

Los tipos inválidos producen `TypeError`; las duraciones, drivers u orígenes fuera de las reglas producen `ValueError`.

```python
from orionis.foundation.config.validation import (
    validate_store_db,
    validate_store_port,
    validate_store_table,
)

validate_store_table("report_entries")
validate_store_port(6379)
validate_store_db(0)
```

<a id="configuration-logging-validators"></a>

## Validadores específicos de logging

El paquete `orionis.foundation.config.logging.validators` expone dos objetos invocables:

```text
IsValidPath(value: str, *, suffix: bool = False) -> None
IsValidLevel(value: Level | int | str) -> None
IsValidLevel.normalize(value: Level | int | str) -> int
```

`IsValidPath` exige una cadena no vacía terminada en `.log`; con `suffix=True` también exige el marcador literal `{suffix}`. Comprueba el formato, no la existencia ni los permisos del archivo. `IsValidLevel` acepta `Level`, un entero permitido o un nombre textual de nivel; `normalize()` devuelve el entero canónico y `IsValidLevel(...)` solo valida. Los niveles son `DEBUG=10`, `INFO=20`, `WARNING=30`, `ERROR=40` y `CRITICAL=50`.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in documentation assertions.
# Keep assertions in documentation verification commands and test helpers.
"""Validate log file formats and normalize levels."""

from orionis.foundation.config.logging.validators import IsValidLevel, IsValidPath


IsValidPath("storage/logs/application.log")
IsValidPath("storage/logs/application-{suffix}.log", suffix=True)
IsValidLevel("warning")
assert IsValidLevel.normalize(" INFO ") == 20
```

Los tipos incorrectos producen `TypeError` y los formatos o niveles no admitidos producen `ValueError`. Consulta [Logging](/es/logging) para elegir canales, rutas y rotación.

<a id="configuration-secret-key"></a>

## Helper de generación de secretos

```text
SecretKey.random(length: int = 32) -> str
```

`orionis.foundation.config.session.helpers.secret_key.SecretKey.random()` delega en la generación segura de bytes aleatorios y devuelve su representación hexadecimal: el valor predeterminado genera 32 bytes y una cadena de 64 caracteres. `length` es la cantidad de bytes, no la longitud del texto resultante. El helper no guarda la clave ni modifica la configuración.

```python
# ruff: noqa: PLR2004, S101
# Keep expected fixture values visible in documentation assertions.
# Keep assertions in documentation verification commands and test helpers.
"""Generate an independent demonstration secret without storing it."""

from orionis.foundation.config.session.helpers.secret_key import SecretKey


generated_key = SecretKey.random()
assert len(generated_key) == 64
```

Utilízalo al preparar un secreto que tu componente vaya a conservar en la configuración segura del despliegue. No lo llames como fábrica para cambiar un secreto persistente en cada arranque o worker. Aunque está ubicado en `config/session/helpers`, el servicio de sesiones actual no lo utiliza automáticamente ni expone un campo `secret_key` para conectarlo: no necesitas añadir ese ajuste a `config/session.py`. El helper no añade validación propia de `length`; los argumentos inválidos propagan los errores del generador utilizado.

<a id="configuration-type-index"></a>

## Referencia de familias de configuración

La tabla de secciones enlaza la configuración operativa de cada componente. Los tipos auxiliares de esas familias se enumeran a continuación para localizar su referencia; las opciones de Database, correo, storage o autenticación se mantienen en sus guías y no se duplican aquí.

| Familia y referencia | Clases y enums definidos |
| --- | --- |
| [app](/es/application/configuration#configuration-app) | `App`, `Cipher`, `Environments` |
| [auth](/es/authentication/configuration-and-guards) | `Auth`, `Identity`, `PasswordReset`, `RememberAuth`, `SessionAuth`, `Tokens`, `Guards` |
| [cache](/es/cache/configuration) | `Cache`, `Database`, `File`, `Memcached`, `Memory`, `Redis`, `Stores`, `Drivers` |
| [database](/es/database/configuration) | `Connections`, `Database`, `MySQL`, `Oracle`, `PGSQL`, `Redshift`, `SQLite`, `SQLServer`, `ConnectionName`, `MySQLCharset`, `MySQLCollation`, `MySQLEngine`, `OracleEncoding`, `OracleNencoding`, `PGSQLCharset`, `PGSQLCollation`, `PGSQLSSLMode`, `RedshiftSSLMode`, `SQLiteForeignKey`, `SQLiteJournalMode`, `SQLiteSynchronous`, `SQLServerCharset` |
| [filesystems](/es/storage/configuration) | `S3`, `Azure`, `Disks`, `Filesystems`, `GCS`, `Local`, `Public`, `DiskName` |
| [hashing](/es/cryptography/hashing/password-storage) | `Argon2`, `Bcrypt`, `Hashing`, `Drivers` |
| [http](/es/http/middleware) | `HTTPBodyLimits`, `Cors`, `HTTPCsrf`, `HTTP`, `HTTPProxies`, `HTTPRateLimit`, `Redis`, `HTTPSecurity`, `HTTPWebSocket` |
| [http_client](/es/http-client/reference) | `HttpClientConfig`, `HttpClientProfile` |
| [inertia](/es/inertia/configuration) | `InertiaConfig` |
| [logging](/es/logging/writing-logs) | `Channels`, `Chunked`, `Daily`, `Hourly`, `Logging`, `Monthly`, `Stack`, `Weekly`, `Level` |
| [mail](/es/mail/configuration) | `File`, `FromAddress`, `Mail`, `Mailers`, `Smtp`, `MailDriver` |
| [mcp](/es/mcp/stdio-and-configuration) | `McpConfig` |
| [openapi](/es/openapi/configuration) | `OpenAPIConfig`, `Info`, `Contact`, `License` |
| [queue](/es/queues/configuration) | `Connections`, `Database`, `Failed`, `Queue`, `Redis`, `Sync`, `Worker`, `Drivers` |
| [realtime](/es/realtime/protocol-and-streaming) | `RealtimeConfig` |
| [scheduler](/es/console/scheduler-configuration) | `Database`, `Memory`, `Redis`, `Scheduler`, `Stores`, `Drivers` |
| [session](/es/sessions/configuration-and-security) | `Session`, `SessionDriver`, `SameSitePolicy`, `SecretKey` |
| [testing](/es/testing/writing-and-running-tests) | `Testing`, `VerbosityMode` |
| [vite](/es/views/vite) | `ViteConfig` |
| [view](/es/views/configuration-and-cache) | `View` |

Continúa con la [API de aplicación](/es/application/api), [Opciones de bootstrap](/es/application/bootstrap) y [Proveedores de servicios](/es/application/container/providers).
