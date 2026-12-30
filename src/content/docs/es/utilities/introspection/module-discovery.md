---
title: "ModuleInspector"
description: "Descubrir módulos, analizar imports, cargar clases y localizar dataclasses frozen."
editUrl: true
lastUpdated: false
---

Estas guías se ejecutan dentro de tu **aplicación Orionis existente**, con su entorno y bootstrap actuales. Ejecuta los comandos desde su raíz. No se crea otra aplicación, no se inicia otro loop y no se cambian sus proveedores ni dependencias.


`ModuleInspector` ofrece cuatro operaciones para descubrir módulos, filtrar archivos por imports y recuperar clases o dataclasses de módulos importables. Todas se invocan directamente desde la clase; no necesitan crear un inspector. Orionis utiliza estas operaciones en el descubrimiento de configuración y componentes de la aplicación.

```text
from orionis.introspection import ModuleInspector
```

## Elegir la operación

| Operación | Entrada | ¿Ejecuta el módulo? | Resultado |
| --- | --- | --- | --- |
| `discoverModules` | Directorios `Path`. | No. | Nombres de módulos en un `set[str]`. |
| `fileImportsAny` | Archivo `Path` y nombres de imports. | No; analiza su AST. | `bool`. |
| `loadClass` | Módulo y nombre de clase, o metadata. | Puede ejecutarlo al importar. | La clase (`type`), sin instanciar. |
| `discoverFrozenDataclasses` | Nombres de módulos. | Puede ejecutarlos al importar. | Tuplas de archivo, módulo, nombre y clase. |

No conviertas el resultado del descubrimiento de archivos en una afirmación de que cada módulo se puede importar. La carga depende del `sys.path` del proceso y de las dependencias reales de esos archivos.

## Descubrir archivos sin importarlos

<a id="moduleinspector-method-discovermodules"></a>

### `discoverModules`

```text
@staticmethod
def discoverModules(base_path: Path, target_path: Path) -> set[str]: ...
```

`base_path` y `target_path` son argumentos `Path` obligatorios. Resuelve ambas rutas y recorre recursivamente `target_path`; este debe quedar dentro de `base_path` o se genera `ValueError`. Convierte archivos con extensión exacta `.py` a nombres con puntos, relativos a la base. Devuelve un `set[str]`, sin orden garantizado.

No importa los archivos ni valida que los nombres de directorio sean identificadores Python. Una carpeta inexistente produce un conjunto vacío. Los inicializadores de paquetes se normalizan al nombre del paquete; el inicializador situado en la raíz de la base no añade un nombre vacío. No exige un inicializador para cada carpeta.

Omite directorios llamados `__pycache__` o `site-packages`, sin distinguir mayúsculas. También omite `.env`, `.venv`, `env` y `venv` cuando contienen `pyvenv.cfg`; una carpeta `env` normal sí se recorre. La misma comprobación se aplica a los directorios que conducen desde la base al objetivo. No excluye una carpeta por contener simplemente la palabra `env`.

```python
from pathlib import Path

from orionis.introspection import ModuleInspector

print(ModuleInspector.discoverModules(Path.cwd(), Path("app/services")))
```

## Filtrar imports con AST

<a id="moduleinspector-method-fileimportsany"></a>

### `fileImportsAny`

```text
@staticmethod
def fileImportsAny(file_path: Path, target_modules: set[str], *, allow_empty: bool=False) -> bool: ...
```

`file_path: Path` y `target_modules: set[str]` son obligatorios; `allow_empty=False` es keyword-only. Devuelve `True` si algún nodo `import x` tiene un nombre exacto del conjunto o algún `from x import ...` tiene ese módulo exacto. Un alias no cambia la coincidencia. `import app.services.worker` no coincide por prefijo con `app.services`.

El recorrido AST incluye imports dentro de funciones, condiciones y bloques `TYPE_CHECKING`: detectarlos no prueba que se ejecuten. No ejecuta imports dinámicos con `importlib` ni resuelve imports relativos al paquete; compara el texto del campo AST `module`.

Devuelve `False` para un conjunto objetivo vacío, ruta ausente/no archivo, errores de sintaxis o fuente no decodificable. Admite declaraciones de codificación Python y BOM UTF-8. Con módulos objetivo no vacíos, `allow_empty=True` acepta archivos solo con espacios; los comentarios no cuentan como vacío. Otros errores de lectura, como permisos, se propagan.

```python
import math
from pathlib import Path

from orionis.introspection import ModuleInspector

print(ModuleInspector.fileImportsAny(Path("app/services/introspection_examples.py"), {"math"}))
```

## Cargar una clase

<a id="moduleinspector-method-loadclass"></a>

### `loadClass`

```text
@classmethod
def loadClass(cls: type, module_path: str | None=None, class_name: str | None=None, *, metadata: dict[str, str] | None=None) -> type: ...
```

Es un método de clase. Devuelve el objeto `type` encontrado, sin llamar a su constructor. Hay dos formas de uso:

- `module_path` y `class_name`: nombres explícitos, ambos con valor predeterminado `None` en la firma. Para una carga válida proporciona ambos.
- `metadata`, keyword-only, con claves `"module"` y `"class"`: se utiliza únicamente si ambos argumentos explícitos son `None`. Acepta un `dict` o un `MappingProxyType` no vacío. No completa automáticamente un argumento explícito que falte ni mezcla ambos formatos.

Consulta `sys.modules`, importa si hace falta y lee el atributo de clase actual. Los alias de clases importadas son válidos. No construye la clase.

Un módulo desconocido genera `ImportError`; un nombre ausente, `AttributeError`; un valor que no sea clase, `TypeError`. La metadata incompleta o tipos incorrectos pueden producir los errores de las llamadas de importación o de `getattr`; no hay un validador adicional que convierta todos esos casos en una única excepción. Excepciones distintas de `ImportError` durante la importación se propagan.

No conserva una caché de clases separada: reemplazar la clase en el módulo es visible en la siguiente llamada. Sigue aplicándose la caché de módulos Python; el método no recarga automáticamente archivos fuente.

```python
from orionis.introspection import ModuleInspector

print(ModuleInspector.loadClass("app.services.introspection_examples", "ReportService"))
```

## Descubrir dataclasses inmutables

<a id="moduleinspector-method-discoverfrozendataclasses"></a>

### `discoverFrozenDataclasses`

```text
@staticmethod
def discoverFrozenDataclasses(modules: set[str]) -> set[tuple[str, str, str, type[Any]]]: ...
```

`modules: set[str]` es obligatorio. Importa cada módulo e inspecciona sus variables buscando clases cuyo `__module__` coincida con el módulo y cuyo **propio** `__dict__` contenga `__dataclass_params__` con `frozen=True`. No incluye dataclasses reexportadas, mutables ni subclases no redecoradas que solo hereden esos metadatos.

Devuelve un conjunto de tuplas `(file_stem, module_path, attribute_name, class_type)`. `file_stem` es el nombre del archivo sin extensión; si el módulo no tiene `__file__`, usa `"unknown"`. El tercer elemento es el nombre del atributo en el módulo y puede ser un alias de la misma clase. No construye instancias y no impone un orden. Un conjunto vacío devuelve un conjunto vacío.

Cualquier excepción durante la importación o la inspección de un módulo se envuelve en `RuntimeError`, conservando su causa; la operación no continúa silenciosamente con los demás módulos.

```python
from orionis.introspection import ModuleInspector

print(ModuleInspector.discoverFrozenDataclasses({"app.services.introspection_examples"}))
```

## Ejemplo completo: descubrir y cargar un plugin

El caso nativo completo siguiente demuestra las etapas para inspeccionar un plugin de aplicación: encuentra el módulo compartido en el directorio de servicios de la aplicación existente, analiza sus imports mediante AST, carga `ReportService` a partir de metadatos confiables y descubre la dataclass frozen `ReportOptions`. Un archivo Python temporal separado lanza un error si se ejecuta: el descubrimiento de archivos y el análisis AST funcionan sin importarlo. El caso no modifica `sys.path` ni importa ese archivo temporal.


En un proyecto real, la raíz de la aplicación ya debe ser importable. Ordena explícitamente los conjuntos con `sorted()` si necesitas un registro reproducible; la herramienta no establece prioridad entre plugins. La clase devuelta por `loadClass()` todavía debe registrarse o construirse según el contrato de tu aplicación.

## Acceso e inyección de dependencias

`ModuleInspector` no necesita datos de construcción: usa métodos estáticos y de clase. Puede ser un parámetro concreto de un componente resuelto por el contenedor, pero la caché de imports Python sigue siendo global al proceso. El uso directo suele ser suficiente para operaciones de inicialización. No existe una interfaz `IModuleInspector` exportada ni un mecanismo de inyección de nombres de módulo.


[Inspeccionar un módulo importado](/es/utilities/introspection/modules) · [Aplicación y contenedor](/es/application).


## Ejemplo completo en la aplicación existente

Primero guarda el módulo compartido `app/services/introspection_examples.py` mostrado en [la introducción](/es/utilities/introspection#modulo-compartido-de-la-aplicacion). Contiene las clases y funciones importables usadas por el caso siguiente. Si esos nombres ya existen en tu proyecto, utiliza otros y ajusta sus imports; no sobrescribas código existente.

```python title="tests/introspection_docs/test_module_discovery.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions and exception checks.
"""Check module discovery within the existing application."""

from orionis.test import TestCase
from pathlib import Path
from tempfile import TemporaryDirectory
from types import MappingProxyType
from orionis.foundation.contracts.application import IApplication
from orionis.introspection import ModuleInspector
from app.services.introspection_examples import ReportOptions, ReportService


class TestIntrospectionModuleDiscovery(TestCase):
    """Verify the documented module discovery workflow."""

    def testBehavior(self, app: IApplication) -> None:
        """Check metadata and preserve the state owned by this example.

        Parameters
        ----------
        app : IApplication
            Existing application supplied by the native test runner.

        Returns
        -------
        None
            Complete the reflection assertions and restore any local mutation.
        """
        name = "app.services.introspection_examples"
        source = app.basePath / "app/services/introspection_examples.py"
        candidates = ModuleInspector.discoverModules(app.basePath, source.parent)
        self.assertIn(name, candidates)
        self.assertTrue(ModuleInspector.fileImportsAny(source, {"dataclasses"}))
        self.assertFalse(
            ModuleInspector.fileImportsAny(source, {"dataclasses.dataclass"}),
        )
        metadata = MappingProxyType({"module": name, "class": "ReportService"})
        self.assertIs(ModuleInspector.loadClass(metadata=metadata), ReportService)
        expected = ("introspection_examples", name, "ReportOptions", ReportOptions)
        self.assertIn(expected, ModuleInspector.discoverFrozenDataclasses({name}))
        with TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "plugins"
            target.mkdir()
            file = target / "candidate.py"
            file.write_text(
                "raise RuntimeError('must not execute')\n", encoding="utf-8",
            )
            self.assertEqual(
                ModuleInspector.discoverModules(root, target), {"plugins.candidate"},
            )
            self.assertFalse(ModuleInspector.fileImportsAny(file, {"dataclasses"}))
            self.assertEqual(
                ModuleInspector.discoverModules(root, root / "absent"), set(),
            )
```

Ejecuta este caso con la CLI de la misma aplicación:

```shell
uv run orionis tests --start-dir tests/introspection_docs/test_module_discovery.py --no-panel --verbosity 1
```

Debe ejecutar **un caso aprobado**. La CLI proporciona la aplicación y sus servicios; `unittest.main()` no realiza ese arranque. El caso inspecciona solo código conocido, conserva la fuente en archivos importables y restaura las mutaciones que realiza. No uses los reflectores para aceptar o ejecutar código proporcionado por un cliente.
