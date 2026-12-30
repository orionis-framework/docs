---
title: "Descubrimiento y caché de comandos"
description: "Cómo se reconstruyen comandos, qué persiste su caché y cómo configurar e invalidar metadatos compilados."
editUrl: true
lastUpdated: false
---

La caché del CLI conserva **metadatos de comandos**, no resultados de ejecución, instancias del contenedor ni tareas programadas. Su almacenamiento es un archivo local de `FileBasedCache`; no selecciona el driver de la fachada Cache ni los drivers de Queues o del scheduler.

<a id="compiled-configuration"></a>

## Activar y configurar la compilación

Revisa la llamada `app.compile(...)` existente en tu `bootstrap/app.py`. Conserva su ruta y lista de invalidación; agrega los directorios de comandos/servicios/rutas si quedan fuera de las rutas monitorizadas. Configúrala antes de `app.create()`. Lo siguiente ilustra esa llamada existente, con directorios que deben existir previamente:

```python
"""Illustrate the application's existing compile configuration."""

app.compile(
    path="storage/framework/bootstrap",
    invalidation_paths=[
        "app", "bootstrap", "config", "resources", "routes", ".env",
    ],
)
```

Su firma es `compile(path: str | None = None, invalidation_paths: list[str] | None = None) -> None`. Sin un `path` propio, la aplicación usa `storage/framework/cache`; la plantilla anterior lo cambia explícitamente a `storage/framework/bootstrap`. Las rutas se resuelven respecto a la raíz de aplicación y se validan. Los archivos/directorios de invalidación deben existir para clasificarse y monitorizarse.

El loader solo crea persistencia si `app.compiled` está activo. Sin `compile()`, descubre los comandos en memoria en cada proceso. No existe una variable `COMMAND_CACHE_DRIVER` ni un driver Redis de metadatos CLI en esta implementación.

Combina estos ajustes con las declaraciones existentes del arranque. Conserva los demás archivos de rutas y el único paso final de creación.

```python
def configure_console(app):
    app.withRouting(console="routes/console.py")
    return app.create()
```

<a id="command-persistence"></a>

## Qué se guarda y dónde

El archivo se llama **`commands`**, sin extensión, dentro de `app.compiledPath`. Con la plantilla anterior es `storage/framework/bootstrap/commands`. Guarda el módulo, clase y método de cada comando, su firma, descripción, timestamps y las definiciones de `Argument`.

La envoltura de `FileBasedCache` añade versión de formato y hash de fuentes. Los valores se serializan como JSON mediante el serializador de caché; el parser `argparse` se reconstruye al cargar cada comando, no se persiste como objeto Python ejecutable. La escritura del serializador utiliza un archivo temporal y reemplazo del destino.

Para los conversores `type_`, el loader guarda `__module__` y `__qualname__` y los resuelve por importación. Define los conversores en módulos importables, con nombres estables; una lambda o una función local no es una definición transportable para ese proceso. Esta conversión de metadatos se realiza también cuando la persistencia está desactivada.

Los metadatos actuales guardan los booleanos `default_missing` y `const_missing` separados del marcador `"__MISSING__"`. Por eso un default o const de negocio con el texto literal `"__MISSING__"` conserva su valor string. Los metadatos antiguos sin esos campos interpretan el marcador como sentinel. Defaults, constantes, choices y valores de `extra` deben ser compatibles con el serializador; prefiere valores simples compatibles con JSON.

## Descubrimiento e invalidación

```mermaid
flowchart TD
    accTitle: Descubrimiento y caché de metadatos CLI
    A[Primer acceso al loader] --> B{¿Caché habilitada y válida?}
    B -->|Sí| C[Leer metadatos]
    B -->|No| D[Comandos nativos]
    D --> E[Clases de app_console_commands]
    E --> F[Importar rutas y registros fluidos]
    F --> G[Guardar metadatos si la caché está activa]
    C --> H[Materializar clase y parser cuando se solicitan]
    G --> H
    H --> I[Reutilizar registro en memoria durante el proceso]
```

La caché supervisa las rutas de invalidación de la aplicación, el catálogo de comandos integrados y los metadatos de versión del framework. Un cambio de versión que modifique las opciones de un comando puede invalidar los metadatos almacenados. `FileBasedCache` compara un hash; reutiliza durante medio segundo su hash calculado para evitar recalcularlo en cada consulta de ese objeto.

Una caché ausente, una versión de caché no admitida o un hash distinto provoca reconstrucción; un archivo serializado malformado puede lanzar un error sin recuperación automática. El hash utiliza rutas, fechas de modificación y tamaños, en lugar del contenido completo de cada archivo. No es un TTL de resultados. Una vez que un loader cargó metadatos, mantiene sus indicadores y objetos en memoria: cambiar archivos en disco no recarga automáticamente ese servicio ya iniciado.

`Reactor.info()` añade otra caché en memoria de la lista ordenada de metadatos y devuelve esa misma lista. No la modifiques como mecanismo de registro. Declara rutas y builders antes de cargar comandos.

<a id="invalidate-command-cache"></a>

## Limpiar y regenerar

Después de cambiar firmas, opciones o rutas, puedes limpiar los artefactos de optimización desde una terminal nueva:

```shell
uv run orionis optimize:clear
```

Este comando limpia la optimización de la aplicación, no solamente una entrada de comandos. Para validar las fuentes Python de la aplicación en memoria:

```shell
uv run orionis optimize
```

El comando `optimize` valida las fuentes sin escribir bytecode ni precargar los comandos; los metadatos se reconstruyen al necesitarse. Consulta [mantenimiento](/es/console/built-in-application) para sus operaciones y resultados exactos. Ejecuta después la operación en un proceso nuevo; borrar archivos no elimina los diccionarios de un loader que ya vive en memoria.

Los comandos `bootstrap:*` activan un contexto transitorio de recuperación que evita leer y escribir estas cachés mientras se repara la aplicación. Un contexto de reparación no debe terminar persistido como configuración normal.

<a id="loader-api"></a>

## API pública del loader

La implementación `orionis.console.core.loader.Loader` utiliza `IApplication`. Para el trabajo habitual usa [Reactor](/es/console/reactor-and-injection); estas operaciones sirven para inspección e integración del registro.

| Método | Resultado y comportamiento |
| --- | --- |
| `Loader(app: IApplication)` | Construye el registro vacío; configura el archivo de caché si corresponde. Puede crear su directorio. |
| `async get(signature: str) -> Command \| None` | Carga metadatos y materializa solo el comando solicitado; devuelve `None` si no existe. |
| `async all() -> dict[str, Command]` | Materializa todos los comandos y devuelve el diccionario interno, sin copiarlo. |
| `async load() -> None` | Materializa el registro completo; no ejecuta handlers. |
| `addFluentCommand(signature: str, handler: list[type[Any], str \| None]) -> ICommand` | Añade el builder de clase/método. No invalida un registro ya materializado. |

`ILoader` declara esos cuatro métodos. La lista del handler debe tener al menos una referencia callable con `__name__`; si omites el método, selecciona `__call__`. La construcción del builder valida la existencia del método. Los errores de importación, definición o persistencia pueden propagarse desde el loader; Reactor los trata dentro de su flujo normal de error.

```python
"""Inspect command signatures in a booted application."""

from orionis.console.core.loader import Loader


class CommandInspector:
    """Read the loader's command registry."""

    async def inspect(self, loader: Loader) -> list[str]:
        """Return sorted command signatures.

        Parameters
        ----------
        loader : Loader
            Concrete loader resolved by the application container.

        Returns
        -------
        list[str]
            Registered command signatures in sorted order.
        """
        await loader.load()
        commands = await loader.all()
        return sorted(commands)
```

El proveedor de Reactor resuelve la clase concreta `Loader`; no registra por sí mismo un binding `ILoader -> Loader`. Para inyectar ese contrato en tu propio componente, declara el binding en un provider, o recibe `Loader` directamente. La [referencia](/es/console/api-reference) detalla los servicios nativos y sus contratos.

```python
from orionis.console.core.loader import Loader


async def register_and_check(loader: Loader, handler):
    builder = loader.addFluentCommand("docs:health", [handler])
    builder.description("Inspect inventory health")
    return await loader.get("docs:health")
```

```python
async def inspect_reactor(reactor):
    commands = await reactor.info()
    return len(commands)
```

## Comprobar un comando modificado

Para el [ejemplo de inventario](/es/console/creating-commands), utiliza un proceso CLI nuevo en cada paso:

```shell
uv run orionis optimize:clear
uv run orionis docs:inventory-report --help
uv run orionis docs:inventory-report north --format json
```

La limpieza afecta artefactos de optimización de la aplicación además de comandos. La siguiente consulta reconstruye los metadatos y la invocación JSON comprueba la ejecución. Otra invocación nueva puede reutilizar la persistencia. `optimize` valida sintaxis Python en memoria; no precarga el registro. Una firma nueva, una opción modificada o un handler renombrado también requieren reiniciar los workers o schedulers existentes.

| Síntoma | Comprobación |
| --- | --- |
| No aparece una clase | Ruta `app_console_commands`, módulo importable, subclase de `BaseCommand` definida localmente y firma válida. |
| No aparece una ruta fluida | El archivo existe y está registrado bajo `console` en el bootstrap existente; el registro se ejecuta a nivel de módulo. |
| Persiste la ayuda anterior | Las rutas monitorizadas incluyen los archivos modificados; limpia metadatos y reinicia procesos existentes. |
| Falla la importación de un conversor | Conserva un callable estable a nivel de módulo y despliega su módulo con el comando. No ocultes el fallo usando parsing sin tipo. |
