---
title: "Metadata"
description: "Distingue el código importado, la distribución instalada y el mínimo de Python desde la aplicación."
editUrl: true
lastUpdated: false
---

<a id="diagnosticar-la-compatibilidad-de-python"></a>
<a id="uso-en-componentes-e-inyección"></a>

Trabaja desde la raíz de tu **aplicación Orionis existente**, con su entorno y bootstrap actuales. Añade los archivos indicados únicamente si sus nombres están disponibles. Utiliza estos módulos desde un controlador o servicio de la aplicación activa. El dispatcher HTTP o CLI gestiona su ciclo de vida; los comandos de diagnóstico y tests nativos siguientes son comprobaciones opcionales.

Metadata publica constantes, no una clase `Metadata` ni un servicio que debas inicializar. Importarlas no realiza solicitudes a PyPI. `VERSION` identifica el **código que importó Python**; `importlib.metadata.version(NAME)` consulta la **distribución instalada**. Un checkout en el import path puede producir versiones distintas; ninguna de las dos lecturas consulta la última versión publicada.

## Importación y uso directo

Añade este servicio completo. El diagnóstico conserva `None` cuando no existe metadata de distribución, en lugar de inventar una versión:

```python title="app/services/utilities_metadata.py"
"""Describe imported framework code and installed distribution metadata."""

import sys
from importlib.metadata import PackageNotFoundError, version
import orionis
from orionis.metadata import (
    API, AUTHOR, AUTHOR_EMAIL, DESCRIPTION, DOCS, FRAMEWORK,
    NAME, PYTHON_REQUIRES, SKELETON, VERSION,
)


class FrameworkInfo:
    """Expose framework diagnostics through an injectable application service."""

    def describe(self) -> dict[str, object]:
        """
        Describe the imported code and its distribution without network access.

        Returns
        -------
        dict[str, object]
            Runtime identity, optional distribution version and Python floor.
        """
        try:
            installed = version(NAME)
        except PackageNotFoundError:
            installed = None
        return {
            "name": NAME,
            "runtime_version": VERSION,
            "distribution_version": installed,
            "versions_match": installed == VERSION if installed else None,
            "imported_from": orionis.__file__,
            "description": DESCRIPTION,
            "author": {"name": AUTHOR, "email": AUTHOR_EMAIL},
            "python_minimum": ".".join(map(str, PYTHON_REQUIRES)),
            "python_supported": sys.version_info[:2] >= PYTHON_REQUIRES,
            "links": {
                "package_metadata": API,
                "documentation": DOCS,
                "source": FRAMEWORK,
                "skeleton": SKELETON,
            },
        }
```

`imported_from` ayuda a localizar una instalación equivocada. Es salida administrativa que puede revelar rutas locales; no conviertas todo este diagnóstico en una respuesta pública. La versión y el nombre de tu aplicación siguen en su propia configuración.

## Constantes disponibles

<a id="metadata-constant-name"></a>
<a id="metadata-constant-version"></a>
<a id="metadata-constant-description"></a>
<a id="metadata-constant-author"></a>
<a id="metadata-constant-author-email"></a>
<a id="metadata-constant-python-requires"></a>
<a id="metadata-constant-api"></a>
<a id="metadata-constant-docs"></a>
<a id="metadata-constant-framework"></a>
<a id="metadata-constant-skeleton"></a>

| Constante | Tipo | Propósito |
| --- | --- | --- |
| `NAME` | `str` | Nombre de la distribución: `orionis`. |
| `VERSION` | `str` | Versión del código del framework importado; consúltala dinámicamente. |
| `DESCRIPTION` | `str` | Descripción del framework. |
| `AUTHOR` | `str` | Nombre del autor o mantenedor publicado por el paquete. |
| `AUTHOR_EMAIL` | `str` | Correo de contacto publicado por el paquete. |
| `PYTHON_REQUIRES` | `tuple[int, int]` | Versión mínima de Python como `(major, minor)`, actualmente `(3, 14)`. |
| `API` | `str` | URL de los metadatos JSON de la distribución en PyPI. |
| `DOCS` | `str` | Página principal del proyecto (`https://orionis-framework.com/`). |
| `FRAMEWORK` | `str` | URL del repositorio del framework. |
| `SKELETON` | `str` | URL del repositorio del esqueleto de aplicación. |

Las diez constantes también están disponibles desde `orionis.metadata.framework`. `API` es un endpoint de metadata PyPI, no una URL de tu aplicación ni la referencia API. Las URLs son datos; el consumidor decide si realiza una petición. No las modifiques para configurar tu aplicación.

## Diagnosticar compatibilidad con Python

El servicio compara `sys.version_info[:2]` con `PYTHON_REQUIRES`, que es una tupla `(major, minor)`, actualmente `(3, 14)`. El resultado `python_supported` es un diagnóstico del intérprete actual, no una comprobación de todos los paquetes instalados. Las herramientas de instalación utilizan `Requires-Python` de la distribución; el bootstrap de la aplicación también comprueba el mínimo. No compares versiones como cadenas ni uses este mínimo para inferir compatibilidad con una funcionalidad específica.

## Componentes e inyección de dependencias

Las constantes se leen directamente: un parámetro anotado como `str` no solicita `VERSION` al contenedor. La clase de ejemplo `FrameworkInfo` sí es un servicio concreto que puede construirse sin un binding adicional. Mantén su import disponible en runtime para la reflexión de DI.

```python title="app/console/commands/utilities_metadata_command.py"
"""Print framework metadata inside the existing application."""

import json
from orionis.console.base import BaseCommand
from app.services.utilities_metadata import FrameworkInfo


class UtilitiesMetadataCommand(BaseCommand):
    """Run administrative framework diagnostics through the native CLI."""

    signature: str = "docs:utilities-metadata"
    description: str = "Inspect imported and installed framework versions."
    timestamps: bool = False

    async def handle(self, info: FrameworkInfo) -> int:
        """
        Print metadata resolved by the injected diagnostic service.

        Parameters
        ----------
        info : FrameworkInfo
            Concrete service constructed by the application container.

        Returns
        -------
        int
            Zero after printing administrative metadata.
        """
        self.writeLine(json.dumps(info.describe()))
        return 0
```

```shell
uv run orionis docs:utilities-metadata
```

El resultado diferencia `runtime_version`, `distribution_version` y `versions_match`, además del origen y las diez constantes. En una instalación coherente, ambas versiones coinciden y `versions_match` es `true`. En un checkout sin distribución, el segundo valor y la comparación son `null`.

### Verificar el diagnóstico

```python title="tests/utilities_docs/test_utilities_metadata.py"
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions.
"""Verify the metadata utility workflow through the existing application."""

from orionis.test import TestCase
from importlib.metadata import PackageNotFoundError
from unittest.mock import patch
from orionis.metadata import NAME, VERSION
from app.services.utilities_metadata import FrameworkInfo


class TestUtilitiesMetadata(TestCase):
    """Verify the documented metadata integration."""

    def testMetadata(self, info: FrameworkInfo) -> None:
        """
        Read runtime metadata through an injected application service.

        Parameters
        ----------
        info : FrameworkInfo
            Service constructed by the current application container.

        Returns
        -------
        None
            Complete version and interpreter assertions.
        """
        result = info.describe()
        self.assertEqual(result["name"], NAME)
        self.assertEqual(result["runtime_version"], VERSION)
        self.assertTrue(result["python_supported"])

    def testMissingDistribution(self, info: FrameworkInfo) -> None:
        """
        Retain runtime identity when distribution metadata is unavailable.

        Parameters
        ----------
        info : FrameworkInfo
            Service supplied by the current application.

        Returns
        -------
        None
            Complete the missing-distribution assertions.
        """
        with patch("app.services.utilities_metadata.version",
                   side_effect=PackageNotFoundError(NAME)):
            result = info.describe()
        self.assertIsNone(result["distribution_version"])
        self.assertIsNone(result["versions_match"])
        self.assertEqual(result["runtime_version"], VERSION)
```

```shell
uv run orionis tests --start-dir tests/utilities_docs/test_utilities_metadata.py --no-panel --verbosity 1
```

Los casos heredan de `orionis.test.TestCase`; ejecuta el comando desde la misma raíz. Los métodos seleccionados reciben inyección, no los hooks de preparación o limpieza. Si tu aplicación registra un comando propio llamado `tests`, utiliza `uv run orionis test` con los mismos argumentos.
