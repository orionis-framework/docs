---
title: Guía de Contribución
tableOfContents: true
editUrl: true
lastUpdated: true
template: doc
---

Bienvenido/a a la guía oficial para contribuir a **Orionis Framework**. Aquí encontrarás las mejores prácticas, requisitos y flujos de trabajo para colaborar de manera efectiva, garantizando calidad, seguridad y coherencia en cada aporte.

---

## Repositorios oficiales

El código fuente de Orionis Framework se gestiona en GitHub. Cada componente del ecosistema cuenta con su propio repositorio:

| Repositorio | Descripción |
|---|---|
| [Orionis Framework](https://github.com/orionis-framework/framework) | Núcleo del framework |
| [Orionis Skeleton](https://github.com/orionis-framework/skeleton) | Plantilla base para nuevos proyectos |

---

## Flujo de contribución

A continuación se describe el proceso general para aportar al proyecto:

1. **Haz un fork** del repositorio en el que deseas contribuir.
2. **Crea una rama** desde la rama base apropiada (consulta la sección [Estrategia de ramas](#estrategia-de-ramas)).
3. **Implementa los cambios** siguiendo las convenciones de estilo y calidad del proyecto.
4. **Incluye pruebas** que validen el comportamiento nuevo o modificado.
5. **Ejecuta el análisis estático** con Ruff y SonarQube antes de abrir tu PR.
6. **Abre un Pull Request** y márcalo como *Ready for review* cuando esté listo.
7. **Responde al feedback** de los revisores y realiza los ajustes necesarios.

:::tip[Consejo]
Los PR serán revisados únicamente cuando estén marcados como **"Ready for review"** y todas las pruebas asociadas estén aprobadas. Los PR inactivos en estado de "borrador" podrán ser cerrados tras algunos días, según lo determinen los mantenedores.
:::

---

## Reporte de errores

Para una colaboración eficiente, **envía siempre tus correcciones mediante Pull Requests** en vez de reportar errores por correo o foros. Todo ajuste debe incluir pruebas que validen su funcionamiento.

Al reportar un error, incluye:

- Un **título claro y conciso** que describa el problema.
- Una **descripción detallada** con el comportamiento esperado vs. el obtenido.
- **Pasos para reproducir** el error de forma consistente.
- **Información del entorno**: versión de Python, sistema operativo y versión de Orionis.
- Un **ejemplo de código reproducible** mínimo.

:::caution[Advertencias erróneas en herramientas]
Si detectas advertencias incorrectas en tu IDE, SonarQube, Ruff u otras herramientas al usar Orionis Framework, **no crees un issue en GitHub**. En su lugar, envía un PR para corregir el inconveniente directamente.
:::

---

## Discusión sobre el desarrollo

¿Tienes ideas para nuevas características o mejoras? Compártelas en el [tablero de discusiones de GitHub](https://github.com/orgs/orionis-framework/discussions). Se recomienda estar dispuesto a colaborar en la implementación, ya sea aportando código o ayudando en el desarrollo.

No todas las propuestas serán aceptadas; los mantenedores evaluarán cada sugerencia considerando la visión, los objetivos y la hoja de ruta del proyecto. Las propuestas deben aportar valor real y priorizar soluciones que beneficien a la comunidad.

---

## Estrategia de ramas

Elige la rama destino de tu PR según el tipo de cambio:

| Tipo de cambio | Rama destino | Ejemplo |
|---|---|---|
| Corrección de errores | Última versión estable | `1.x` |
| Mejoras menores y compatibles | Última versión estable | `1.x` |
| Nuevas características o cambios incompatibles | `master` | — |

:::note[Nota]
No envíes correcciones a `master` salvo que el error afecte exclusivamente a funcionalidades de la próxima versión principal.
:::

---

## Pruebas

Toda contribución **debe incluir pruebas** que validen los cambios realizados. Se espera que:

- Los **bug fixes** incluyan al menos un test que reproduzca el error corregido.
- Las **nuevas funcionalidades** incluyan tests unitarios y, cuando corresponda, tests de integración.
- Las pruebas sigan las convenciones existentes del proyecto en cuanto a estructura y nomenclatura.

Desde el checkout del framework, ejecuta la suite pública con el entorno instalado, sin depender de directorios de aplicación:

```shell
uv run --no-sync python -B .github/scripts/run_tests.py --continue-on-error --windows-temp
uv run --no-sync ruff check ./orionis/ --statistics
uv run --no-sync ruff check tests --select D --ignore-noqa --statistics
```

CI prepara ese entorno con `uv sync --locked --extra jwt`, que incluye las pruebas opcionales JWT. Para una selección usa `uv run --no-sync orionis tests --start-dir tests/<component> --no-panel`. Una prueba omitida no es una prueba aprobada. Ejecuta los ejemplos de aplicación desde la raíz de la aplicación existente.

---

## Archivos compilados

:::danger[Importante]
No incluyas cachés locales, dependencias instaladas ni datos de aplicación en un PR. El sitio de API generado bajo `docs/` del framework tiene su propio flujo de publicación: regénéralo desde `orionis/` con `uv run --no-sync python -m tools.pydoctor.build` y valídalo con `uv run --no-sync python -m tools.pydoctor.validate --published docs`. Sigue la guía del core y prepara su grupo de dependencias de documentación antes de compilar. No edites su HTML generado a mano.
:::

---

## Vulnerabilidades de seguridad

Si descubres una vulnerabilidad de seguridad, **no la publiques como un issue público**. En su lugar, envía un correo electrónico a **Raul M. Uñate** a <a href="mailto:raulmauriciounate@gmail.com">raulmauriciounate@gmail.com</a>. Todas las vulnerabilidades serán atendidas con prioridad y de forma confidencial.

---

## Estilo de código

Orionis sigue convenciones propias de estilo, alineadas con frameworks web modernos. Estos son los requisitos obligatorios para todo código:

Guarda cada módulo completo en la ruta indicada dentro de tu aplicación existente. El formateador produce texto; no envía correo. El lector JSON es un helper ordinario, no sustituye el descubrimiento de configuración de Orionis. El constructor guarda un nombre sin abrir una conexión a base de datos.

- **Documentación**: Toda función, clase o método debe incluir docstrings en formato **NumPyDoc**.
- **Anotaciones de tipos**: Todos los parámetros y valores de retorno deben estar tipados con *type hints*.
- **Legibilidad**: El código debe ser claro, coherente y seguir las convenciones del proyecto.

<a id="naming-conventions"></a>

### Convención de nomenclatura

Aplica la siguiente convención en los directorios `orionis/` y `tests/` del framework, incluidos métodos asíncronos, estáticos, de clase y de pruebas:

| Elemento | Convención | Ejemplo |
|---|---|---|
| Clases | *PascalCase* | `EmailService` |
| Métodos públicos | *camelCase* | `sendEmail` |
| Métodos internos | `_camelCase` | `_prepareMessage` |
| Métodos privados | `__camelCase` | `__signMessage` |
| Funciones fuera de clases | *snake_case* | `validate_input` |
| Constantes | *UPPER_SNAKE_CASE* | `MAX_RETRIES` |

Las funciones definidas dentro de otra función o método también usan `snake_case`. Esta regla afecta a las definiciones de funciones y métodos; no cambia nombres de parámetros, variables locales, campos de datos, claves de configuración ni tablas de base de datos.

Conserva los nombres de los protocolos de Python, como `__init__`, `__call__` y `__aenter__`. Cuando una integración exige un nombre específico para un callback, implementa el método en camelCase y expón el nombre requerido mediante un alias. No renombres métodos de bibliotecas externas.

Al desarrollar una extensión, consulta la [referencia de API](https://api.orionis-framework.com/) actual y actualiza conjuntamente definiciones, llamadas, búsquedas por nombre y dobles de prueba. Ejecuta la comprobación de nombres desde la raíz del repositorio del framework:

```bash
uv run --group dev python -m unittest tests.test_naming_conventions
```

### Ejemplo: clase con método

```python title="app/services/contribution_notifications.py"
"""Format notification subjects in the existing application."""


class NotificationFormatter:
    """Format the subject and recipient without sending a message."""

    def formatSubject(self, recipient: str, subject: str) -> str:
        """
        Format a subject for the selected recipient.

        Parameters
        ----------
        recipient : str
            Recipient displayed in the subject.
        subject : str
            Subject supplied by the caller.

        Returns
        -------
        str
            Subject and recipient with surrounding whitespace removed.
        """
        return f"{subject.strip()} / {recipient.strip()}"
```

### Ejemplo: función independiente

```python title="app/services/contribution_config.py"
"""Read an explicitly selected JSON file in the existing application."""

import json
from pathlib import Path


def parse_config_file(file_path: str, encoding: str = "utf-8") -> dict[str, object]:
    """
    Read a JSON object from the selected file.

    Parameters
    ----------
    file_path : str
        Path to the JSON file selected by the caller.
    encoding : str, optional
        Text encoding, defaulting to UTF-8.

    Returns
    -------
    dict[str, object]
        Parsed object without application configuration side effects.

    Raises
    ------
    ValueError
        If the JSON text is invalid.
    TypeError
        If the parsed JSON root is not an object.
    OSError
        If the selected file cannot be read.
    """
    value = json.loads(Path(file_path).read_text(encoding=encoding))
    if not isinstance(value, dict):
        message = "The configuration file must contain a JSON object."
        raise TypeError(message)
    return value
```

---

<a id="api-docstrings"></a>

## Referencia de API y docstrings NumPy

La [referencia de API](https://api.orionis-framework.com/) documenta clases, métodos, parámetros y valores de retorno del framework. Su fuente son los docstrings del directorio `orionis/` del repositorio del framework. Aplica el mismo estilo NumPy a `tests/`; el manual de este repositorio de documentación explica cómo utilizar esas APIs.

Inicia cada docstring con un resumen breve e imperativo. Conserva los encabezados de sección en formato NumPy, con su subrayado y las descripciones indentadas:

- `Parameters`: utiliza los nombres reales de los parámetros y describe sus tipos, valores predeterminados y significado.
- `Returns`: documenta el tipo devuelto y su significado. Una entrada `None` también necesita descripción.
- `Yields`: describe los valores producidos por generadores.
- `Raises`: describe las excepciones relevantes y las condiciones que las provocan.
- `Attributes`: describe los campos de clases o dataclasses cuando corresponda.

Por ejemplo, un constructor puede documentar su efecto explícitamente:

```python title="app/services/contribution_client.py"
"""Store a database name without opening a connection."""


class DatabaseClient:
    """Store the database selected by the application."""

    def __init__(self, database: str) -> None:
        """
        Initialize the database client.

        Parameters
        ----------
        database : str
            Database name supplied by the caller.

        Returns
        -------
        None
            Store the database name for subsequent operations.
        """
        self.database = database
```

La [referencia de API](https://api.orionis-framework.com/) se genera con Pydoctor desde los docstrings del framework. Al cambiar una API, incluye las actualizaciones correspondientes en sus docstrings. Corrige las descripciones incompletas de parámetros, las secciones NumPy inválidas y los enlaces de documentación rotos en los archivos fuente; no edites el HTML generado.

---

## Análisis estático

Orionis Framework utiliza dos herramientas complementarias para asegurar la calidad del código:

| Herramienta | Propósito |
|---|---|
| [Ruff](https://github.com/astral-sh/ruff) | Linting y formateo de código |
| [SonarQube](https://www.sonarqube.org/) | Análisis estático de calidad y seguridad |

**Todo el código debe pasar ambos análisis** sin advertencias ni errores antes de enviar un PR.

### Ruff

Configura tu entorno para ejecutar Ruff y corrige cualquier advertencia antes de enviar tu contribución:

```bash
ruff check .
```

### Configuración de SonarLint para VSCode

Si usas **Visual Studio Code**, añade estas claves al objeto principal de tu archivo `settings.json`, conservando las demás opciones:

```json
{
  "sonarlint.rules": {
    "python:S100": {
        "level": "on",
        "parameters": {
            "format": "^_{0,2}[a-z][a-zA-Z0-9_]*_{0,2}$"
        }
    },
    "python:S2638": {
        "level": "off"
    },
    "python:S1542": {
        "level": "on",
        "parameters": {
            "format": "^_{0,2}[a-z][a-zA-Z0-9_]*_{0,2}$"
        }
    }
  },
  "sonarlint.automaticAnalysis": true
}
```

:::note[Nota]
Esta configuración es específica para VSCode. Si usas otro IDE, adapta las reglas según la documentación de SonarQube/SonarLint para tu entorno.
:::

Estos patrones compartidos aceptan ambos estilos de nombres y no distinguen un método de clase de una función independiente. Utiliza la comprobación de nombres del framework indicada arriba para aplicar la convención de cada ámbito.

### Referencia de reglas personalizadas

| Regla | Estado | Descripción |
|---|---|---|
| `python:S100` | Activa (personalizada) | Permite nombres de métodos en *camelCase* y con guiones bajos iniciales, alineados con el estilo del framework. |
| `python:S1542` | Activa (personalizada) | Acepta los estilos de nombres de funciones y métodos utilizados por el framework. |
| `python:S2638` | Desactivada | Incompatible con la sintaxis de inyección de dependencias utilizada en Orionis. |

### Complejidad cognitiva (`python:S3776`)

Algunos métodos pueden superar el límite de complejidad cognitiva por defecto de **15**. En esos casos:

- **No desactives la regla globalmente.**
- Usa `# NOSONAR` con moderación y solo cuando la complejidad sea justificada y revisada.

Coloca un `# NOSONAR` justificado en la línea afectada solo después de revisar la implementación real. No sustituyas la implementación por puntos suspensivos ni suprimas la regla para todo el módulo.

:::caution[Precaución]
Considera aumentar el umbral de complejidad solo si es estrictamente necesario y justificado por la naturaleza del problema. Documenta la razón en un comentario o en la descripción del PR.
:::

### Verifica los ejemplos en la aplicación existente

Guarda este caso en la aplicación existente y ejecútalo con su comando nativo de pruebas. Todos los archivos que escribe el caso pertenecen a un directorio temporal.

```python title="tests/contribution_docs/test_style.py"
# ruff: noqa: PT009, PT027
# Keep the framework's native TestCase assertions.
"""Verify the contribution examples through the existing application runner."""

from pathlib import Path
from tempfile import TemporaryDirectory

from app.services.contribution_client import DatabaseClient
from app.services.contribution_config import parse_config_file
from app.services.contribution_notifications import NotificationFormatter
from orionis.test import TestCase


class TestContributionStyle(TestCase):
    """Exercise the complete style examples with owned input data."""

    def testFormatSubject(self) -> None:
        """
        Format a subject without sending mail.

        Returns
        -------
        None
            Verify that both supplied values participate in the result.
        """
        result = NotificationFormatter().formatSubject(" user@example.com ", " Report ")
        self.assertEqual(result, "Report / user@example.com")

    def testReadConfig(self) -> None:
        """
        Read a test-owned JSON object.

        Returns
        -------
        None
            Verify the parsed object without modifying application settings.
        """
        with TemporaryDirectory() as directory:
            source = Path(directory) / "settings.json"
            source.write_text('{"enabled": true}', encoding="utf-8")
            self.assertEqual(parse_config_file(str(source)), {"enabled": True})

    def testRejectArray(self) -> None:
        """
        Reject a JSON root that is not an object.

        Returns
        -------
        None
            Verify the documented validation error.
        """
        with TemporaryDirectory() as directory:
            source = Path(directory) / "settings.json"
            source.write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(TypeError, "must contain a JSON object"):
                parse_config_file(str(source))

    def testStoreDatabase(self) -> None:
        """
        Store a database name without a connection.

        Returns
        -------
        None
            Verify the constructor's documented effect.
        """
        self.assertEqual(DatabaseClient("reports").database, "reports")
```

```shell
uv run --no-sync orionis tests --start-dir tests/contribution_docs --no-panel
```

---

¡Gracias por contribuir a Orionis Framework! Tu colaboración ayuda a mejorar la calidad y la experiencia de desarrollo para toda la comunidad.
