---
title: "Bootstrap y configuración compilada"
description: "Activa la persistencia JSON del bootstrap, conoce sus archivos e invalida la configuración al cambiar el entorno."
editUrl: true
lastUpdated: false
---

Resuelve las opciones de servicios en los archivos de configuración y consúmelas mediante `IApplication.config()`. Así, una petición, un comando o un job utiliza los ajustes seleccionados para su proceso. `Env` y `env()` siguen disponibles para operaciones deliberadas sobre el entorno; una lectura posterior del entorno no actualiza la configuración de la aplicación.

La compilación permite reutilizar el resultado del bootstrap en otros arranques. Persiste JSON dentro de `storage/framework`, pero **no crea una copia independiente de todas las variables de `.env`**. Esta guía amplía la aplicación existente y el [ejemplo validado de `config/reports.py`](/es/environment#reports-example).

## Activar la persistencia en el bootstrap

Abre el `bootstrap/app.py` existente. Conserva su instancia de aplicación, registros, callbacks de ciclo de vida y `app.create()`. Adapta su llamada existente a `app.compile(...)` antes de los registros y de la creación, manteniendo las rutas de invalidación del proyecto. Para el skeleton Blank utilizado aquí, la llamada es:

```python
# ruff: noqa: F821
# Use the app already defined in the existing bootstrap/app.py.
app.compile(
    path="storage/framework/bootstrap",
    invalidation_paths=[
        "app",
        "bootstrap",
        "config",
        "database/factories",
        "database/migrations",
        "database/schemas",
        "database/seeders",
        "resources",
        "routes",
        ".env",
    ],
)
```

La firma es:

```text
compile(
    path: str | None = None,
    invalidation_paths: list[str] | None = None,
) -> None
```

| Parámetro | Comportamiento |
| --- | --- |
| `path` | Directorio de persistencia. Las cadenas relativas se resuelven respecto a la raíz de la aplicación. Si se omite, se utiliza `storage/framework/cache`; este bootstrap selecciona `storage/framework/bootstrap`. El directorio se crea cuando es necesario. |
| `invalidation_paths` | Archivos y directorios existentes cuyos metadatos participan en la invalidación. No se añaden entradas del proyecto por defecto. El artefacto de configuración también monitoriza `core_paths.py`, `core_config.py` y `core_providers.py` del framework. |

`compile()` es síncrono, devuelve `None` y se invoca como una sentencia independiente. No existe un argumento `env=True` ni un método de compilación del entorno. Sin `app.compile()`, el arranque sigue construyendo y validando la configuración, sin esta persistencia. `app.compiled` indica que la caché está activada, también cuando no hay una instantánea válida; no demuestra su reutilización. `app.compiledPath` expone el directorio efectivo.

Incluye `.env` **explícitamente** y comprueba que exista cuando se ejecute `compile()`. Las rutas se clasifican entonces: las inexistentes no quedan registradas. Los directorios monitorizados aportan sus archivos `*.py` recursivamente, por lo que monitorizar solo la raíz no incluye `.env`. Añade expresamente cualquier otro archivo dotenv existente o entrada de bootstrap que no sea Python.

```python
def finish_bootstrap(app):
    return app.create()
```

## Qué se almacena

Con el bootstrap anterior, los archivos son:

| Archivo | Contenido y consumidor |
| --- | --- |
| `storage/framework/bootstrap/config` | Instantánea del bootstrap: configuración resuelta, rutas de directorios, descriptores de proveedores, archivos de rutas, middleware, kernels, scheduler y manejador de excepciones. La lee `Application`. |
| `storage/framework/bootstrap/commands` | Metadatos del registro de comandos y sus argumentos. Los consume el loader de Reactor al descubrir comandos. |
| `storage/framework/bootstrap/routes` | Metadatos compilados de rutas. Los consume el loader de rutas cuando se necesitan. |

Contienen **JSON y no tienen extensión**. No se llaman `config.json`, `env.json` ni `commands.json`. Los artefactos de comandos y rutas se generan cuando sus loaders persisten los registros; activar la compilación no crea todos los archivos inmediatamente.

| Campo de la envoltura | Significado |
| --- | --- |
| `__meta__.version` | Versión del formato de caché. |
| `__meta__.generatedAt` | Instante de generación como timestamp Unix en segundos; no es una fecha de caducidad. |
| `__meta__.sourcesHash` | Huella de los metadatos de las fuentes monitorizadas. |
| `__data__` | Datos serializados del componente. |

El serializador etiqueta tipos admitidos como `Path`, bytes, tuplas, conjuntos y enums para reconstruirlos. Los proveedores y otros componentes se conservan como referencias de módulos y clases, no como instancias activas. La escritura utiliza un archivo temporal hermano único antes de reemplazar el destino. Decodificar referencias a tipos puede importar módulos: acepta artefactos únicamente de fuentes de confianza.

El artefacto `config` guarda **los valores que llegaron a la configuración**, incluidos los leídos desde `.env`. No exporta todas las entradas de `Env.all()` ni todo `os.environ`. Una variable no utilizada por la configuración no se incorpora por el simple hecho de existir en `.env`.

Los valores sensibles que sí participan pueden estar presentes, incluidas las credenciales y la clave de aplicación. JSON y Base64 no los cifran ni autentican. Restringe el acceso de lectura y escritura, excluye los artefactos del control de versiones y de los directorios públicos, y créalos por separado para cada entorno de despliegue. Diagnostica con claves seleccionadas sin datos sensibles; no imprimas la instantánea completa ni todo el entorno.

```python
from orionis.support.structures.freezer import FreezeThaw


def copy_settings(section):
    frozen = FreezeThaw.freeze(section.toDict())
    return FreezeThaw.thaw(frozen)
```

## Ciclo de carga

```mermaid
flowchart TD
    accTitle: Del entorno a la configuración compilada
    A[El bootstrap existente llama app.compile] --> B{¿Instantánea válida?}
    B -->|No| C[Descubrir config e instanciar dataclasses congeladas]
    C --> D[Combinar campos y validar secciones del core]
    D --> E[Persistir bootstrap y congelar configuración]
    B -->|Sí| F[Restaurar y congelar configuración del bootstrap]
    E --> G[Registrar proveedores para este proceso]
    F --> G
    G --> H[Leer app.config en los consumidores de la aplicación]
```

En un arranque en frío, `app.create()`:

1. Descubre e importa los módulos Python del directorio `config` configurado. Selecciona las dataclasses congeladas declaradas en cada módulo; las dataclasses importadas no son declaraciones locales.
2. Instancia cada clase seleccionada sin argumentos. Cada campo obligatorio necesita un valor predeterminado o una fábrica. Utiliza una sola dataclass de configuración por archivo y nombres de archivo únicos: `config/reports.py` produce la sección `reports`. El nombre de clase no determina esa clave.
3. Obtiene los campos mediante `toDict()` cuando está disponible y `dataclasses.asdict()` en caso contrario. Los campos del archivo prevalecen sobre los campos programáticos del bootstrap en la misma sección. La combinación es superficial: un valor anidado posterior sustituye al anterior.
4. Construye las entidades del core con los campos efectivos, valida sus secciones y completa los valores omitidos. Las secciones de aplicación como `reports` no tienen esquema integrado. Las anotaciones no validan valores por sí solas; conserva `Reports.__post_init__()` del ejemplo. Un error al construir o convertir la dataclass se envuelve en `RuntimeError` e impide la persistencia normal de ese resultado.
5. Reúne los metadatos de proveedores, persiste el bootstrap construido cuando está habilitado, lo congela y prepara la copia de configuración para ejecución.

En un arranque con caché, `compile()` comprueba el formato, la huella de fuentes y el diccionario decodificado. `Application` exige además las secciones de configuración y los descriptores de proveedores del core. Una instantánea compatible se restaura y confirma antes de los setters posteriores del bootstrap, que conservan los ajustes de caché. `create()` omite el descubrimiento de módulos de configuración, la construcción de dataclasses y la construcción de entidades del core. Las lecturas de entorno de esas fábricas omitidas no se repiten.

Esto **no garantiza que ninguna API de entorno se ejecute durante todo el arranque**. Otro código del bootstrap, las referencias a componentes importadas, los proveedores y los callbacks de ciclo de vida todavía pueden acceder al entorno. Los proveedores se registran para el proceso actual y los callbacks deben registrarse por proceso. Mantén a los consumidores de la aplicación sobre la configuración resuelta.

Las órdenes de reparación `bootstrap:*` utilizan un contexto de recuperación que evita leer y escribir la instantánea de configuración, para no persistir como normales los ajustes transitorios de una reparación.

```python
from orionis.environment import Env

def reload_in_maintenance():
    if Env.reload():
        return Env.get("REPORT_LIMIT", 25)
    return None
```

```python
from orionis.environment import env


def compare_name(app):
    return env("APP_NAME", "Reports"), app.config("app.name")
```

<a id="runtime-configuration"></a>

## Leer la configuración durante la ejecución

Utiliza el comando completo `docs:environment-report` del [ejemplo de aplicación](/es/environment#reports-example). Recibe `IApplication` mediante inyección e imprime únicamente `reports.limit` y `reports.enabled`. Desde la raíz de la aplicación existente, utiliza la CLI nativa:

```shell
uv run --no-sync orionis docs:environment-report
```

El comando utiliza el bootstrap existente y el ciclo de vida normal de consola. Sin ninguna variable de informes definida, los valores predeterminados son `100` y `False`. Las asignaciones opcionales del ejemplo, `REPORTS_LIMIT=int:100` y `REPORTS_ENABLED=bool:on`, se resuelven como `100` y `True`. Depende de los ajustes resueltos, tanto si se utiliza una instantánea como si no.

`app.config("seccion.clave")` funciona con y sin persistencia y devuelve `None` si la ruta no existe. Su segundo argumento no es un valor predeterminado de consulta: **modifica** la configuración en memoria. `app.config()` expone el diccionario de ejecución; evita volcarlo para diagnosticar.

La restauración de tipos del JSON es distinta de la preparación para ejecución. `FreezeThaw.freeze()` congela los contenedores del bootstrap y `FreezeThaw.thaw()` crea la copia de ejecución: las secuencias congeladas se convierten en listas. Una tupla leída mediante `Env` en configuración se consulta como `list` mediante `app.config()`, **también sin caché compilada**. Los conjuntos y los bytes conservan sus tipos en este paso; los conjuntos no se convierten en `frozenset`.

Modificar valores mediante `app.config(...)` no reescribe `.env` ni la instantánea compilada. `app.resetRuntimeConfig()` restaura una copia de los valores del bootstrap ya cargado; no vuelve a leer el entorno. Los servicios que capturaron ajustes anteriores pueden necesitar una nueva construcción o un nuevo proceso.

```python
def restore_test_configuration(app):
    changed = app.resetRuntimeConfig()
    return changed, app.config("app.name")
```

<a id="refresh-compiled-configuration"></a>

## Cambios de entorno e invalidación

La huella aplica SHA-1 a las rutas resueltas ordenadas y sin duplicados, los tiempos de modificación en nanosegundos y los tamaños. Calcula un hash de **metadatos, no del contenido**; los cambios que conservan tamaño y tiempo de modificación pueden pasar inadvertidos. Cada objeto de caché reutiliza su huella durante 0,5 segundos. El intervalo optimiza el escaneo; no es un TTL de configuración. Los procesos nuevos calculan su propia huella.

| Cambio | Efecto |
| --- | --- |
| Cambia de forma detectable un `.env` o una fuente Python monitorizados | El siguiente arranque que compruebe el artefacto no lo reutiliza y lo reconstruye. Una aplicación ya creada conserva sus ajustes. |
| Cambia un archivo dotenv no monitorizado o una entrada externa | Esa entrada no invalida el artefacto. Monitoriza el archivo o invalida expresamente durante el despliegue. |
| Solo cambian variables del sistema operativo | La huella de archivos no cambia. Incluso un proceso nuevo puede reutilizar los ajustes anteriores si no se invalida su artefacto. |
| Se ejecuta `Env.set(..., only_os=True)` o `Env.unset(..., only_os=True)` | Después de inicializar el servicio de entorno, cambia únicamente el entorno del proceso. No invalida la huella ni reconfigura la aplicación existente. |
| Se ejecuta `Env.reload()` | Actualiza la instantánea dotenv seleccionada y el entorno del proceso según las reglas de carga. No reconstruye la configuración de la aplicación, los proveedores ni los servicios. |

Despliega ajustes nuevos actualizando su fuente, invalidando el artefacto compilado cuando los metadatos monitorizados no vayan a cambiar y reiniciando los procesos de aplicación y workers que los necesiten. Para ajustes proporcionados exclusivamente mediante variables del sistema operativo, **invalida el artefacto anterior además de reiniciar**.

Para mantenimiento acotado, elimina el artefacto generado `config` conocido del directorio compilado efectivo con los procesos afectados detenidos; el siguiente arranque lo reconstruye. Elimina el artefacto `commands` o `routes` correspondiente al modificar sus entradas. Sigue la ruta y el procedimiento de despliegue del proyecto existente.

Para la limpieza más amplia de optimización, ejecuta la CLI nativa desde la raíz del proyecto:

```shell
uv run --no-sync orionis optimize:clear
```

`optimize:clear` elimina `config`, `commands` y `routes` del directorio compilado efectivo y también limpia bytecode Python y artefactos de construcción. Revisa su [alcance completo](/es/console/built-in-application) antes de esa operación más amplia. El siguiente arranque o acceso a los loaders regenera los archivos correspondientes. `optimize` valida fuentes Python; no es un comando específico para compilar dotenv.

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

## Verificar la configuración y la invalidación

Después de añadir `config/reports.py` del [ejemplo de aplicación](/es/environment#reports-example), guarda esta prueba completa como `tests/environment/test_compiled_configuration.py`. Recibe la aplicación existente desde el runner nativo. Su segundo caso utiliza un `FileBasedCache` separado y una fuente temporal propia; nunca edita `.env` de la aplicación ni elimina sus artefactos.

```python
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify resolved settings and source-derived cache invalidation."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from orionis.cache import FileBasedCache
from orionis.foundation.contracts.application import IApplication
from orionis.test import TestCase


class TestCompiledConfiguration(TestCase):
    """Verify configuration through the existing application and an owned cache."""

    def testResolvedReports(self, app: IApplication) -> None:
        """
        Keep resolved report settings independent of later process changes.

        Parameters
        ----------
        app : IApplication
            Existing application injected by the native test runner.

        Returns
        -------
        None
            Assert setting types, bounds and stability in this process.
        """
        limit = app.config("reports.limit")
        enabled = app.config("reports.enabled")
        self.assertIs(type(limit), int)
        self.assertGreaterEqual(limit, 1)
        self.assertLessEqual(limit, 1000)
        self.assertIs(type(enabled), bool)

        with patch.dict(os.environ, {"REPORTS_LIMIT": "int:250"}):
            self.assertEqual(app.config("reports.limit"), limit)
            self.assertIs(app.config("reports.enabled"), enabled)

    def testWatchedSourceInvalidatesArtifact(self) -> None:
        """
        Rebuild an owned artifact after a monitored file changes.

        Returns
        -------
        None
            Assert a warm hit, a process-only hit and a source-change miss.
        """
        with TemporaryDirectory(prefix="orionis-compiled-docs-") as directory:
            root = Path(directory)
            source = root / "reports.env"
            source.write_text("REPORTS_LIMIT=int:100\n", encoding="utf-8")
            before = {"reports": {"limit": 100, "enabled": False}}
            cache = FileBasedCache(
                root / "compiled", "config", monitored_files=[source],
            )
            cache.save(before)

            warm = FileBasedCache(
                root / "compiled", "config", monitored_files=[source],
            )
            self.assertEqual(warm.get(), before)
            with patch.dict(os.environ, {"REPORTS_LIMIT": "int:250"}):
                process_only = FileBasedCache(
                    root / "compiled", "config", monitored_files=[source],
                )
                self.assertEqual(process_only.get(), before)

            source.write_text(
                "REPORTS_LIMIT=int:250\nREPORTS_ENABLED=bool:on\n",
                encoding="utf-8",
            )
            changed = FileBasedCache(
                root / "compiled", "config", monitored_files=[source],
            )
            self.assertIsNone(changed.get())
            after = {"reports": {"limit": 250, "enabled": True}}
            changed.save(after)
            self.assertEqual(changed.get(), after)
```

Ejecútala mediante la aplicación existente:

```shell
uv run --no-sync orionis tests --start-dir=tests/environment
```

El primer caso comprueba los tipos, los límites y la independencia de la sección real frente a un cambio posterior del proceso. El segundo demuestra el comportamiento de la huella de archivos utilizado por la configuración compilada: reutilización, ausencia de invalidación por una variable del sistema operativo y, después, invalidación y sustitución al cambiar un archivo monitorizado. Proporciona expresamente el diccionario de ejemplo; no prueba el descubrimiento de configuración ni el análisis de dotenv. Las instancias nuevas de caché evitan esperar al intervalo de escaneo de la huella.

## Errores y operación

- El directorio compilado necesita permisos de creación y escritura. Los errores de escritura o la serialización de valores no admitidos pueden interrumpir el arranque.
- Un artefacto ausente, vacío o ilegible, una envoltura inválida, una versión de formato distinta, una huella que no coincide o un registro del core incompleto permiten reconstruir. Un JSON mal formado, una etiqueta de tipo desconocida o una referencia de clase irresoluble pueden producir errores de decodificación o importación. Un artefacto corrupto puede requerir su eliminación acotada primero.
- No edites archivos generados para configurar la aplicación. Cambia las fuentes de configuración, invalida cuando sea necesario y reinicia.
- No compartas una instantánea entre instalaciones como sustituto de su bootstrap. Contiene rutas resueltas y referencias a los componentes de la aplicación que la generó.

Continúa con [lectura y tipado del entorno](/es/environment/typed-configuration) o con la [referencia del componente](/es/environment/operations-and-reference).
