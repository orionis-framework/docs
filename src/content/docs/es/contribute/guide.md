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
| [Orionis Docs](https://github.com/orionis-framework/docs) | Manuales en español e inglés publicados en GitHub Pages |

---

## Flujo de contribución

A continuación se describe el proceso general para aportar al proyecto:

1. **Haz un fork** del repositorio en el que deseas contribuir.
2. **Crea una rama** desde la rama base apropiada (consulta la sección [Estrategia de ramas](#estrategia-de-ramas)).
3. **Implementa los cambios** siguiendo las convenciones de estilo y calidad del proyecto.
4. **Incluye pruebas** que validen el comportamiento nuevo o modificado.
5. **Ejecuta las comprobaciones del repositorio que cambiaste.** La integración continua del framework ejecuta los comandos de Ruff y Reactor que aparecen más abajo. Para la documentación, construye el sitio y revisa los dos idiomas.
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
| Cambios para otra versión principal | Confirma el destino con los mantenedores | Consulta las [ramas publicadas del framework](https://github.com/orionis-framework/framework/branches) |
| Documentación de este sitio | Repositorio de documentación | `master` |

:::note[Nota]
Para modificar una guía, edita ambos idiomas. Desde la raíz del repositorio de documentación, ejecuta `npm ci` y después `npm run build`. Inicia la vista previa con `npm run preview` y abre las páginas modificadas en ambos idiomas. GitHub Pages despliega el sitio compilado cuando se acepta un push a `master`. [Instrucciones del repositorio](https://github.com/orionis-framework/docs#contributing)
:::

---

## Pruebas

Toda contribución **debe incluir pruebas** que validen los cambios realizados. Se espera que:

- Los **bug fixes** incluyan al menos un test que reproduzca el error corregido.
- Las **nuevas funcionalidades** incluyan tests unitarios y, cuando corresponda, tests de integración.
- Las pruebas sigan las convenciones existentes del proyecto en cuanto a estructura y nomenclatura.

Desde la raíz del framework, prepara el entorno con el lockfile y ejecuta el mismo lanzador de pruebas que utiliza CI para esta edición. Invoca Reactor en los directorios de pruebas públicos e informa del resultado de cada suite. Revisa los fallos y las omisiones antes de enviar el cambio.

```shell
uv sync --locked --python 3.14
uv run python -B .github/scripts/run_tests.py --continue-on-error --windows-temp
```

---

## Archivos compilados

:::danger[Importante]
No incluyas archivos compilados ni artefactos generados en tus PR. Estos se producen automáticamente a partir del código fuente y **serán rechazados** si se detectan. Esto garantiza la integridad y trazabilidad del proyecto.
:::

---

## Vulnerabilidades de seguridad

Si descubres una vulnerabilidad de seguridad, **no la publiques como un issue público**. En su lugar, envía un correo electrónico a **Raul M. Uñate** a <a href="mailto:raulmauriciounate@gmail.com">raulmauriciounate@gmail.com</a>. Todas las vulnerabilidades serán atendidas con prioridad y de forma confidencial.

---

## Estilo de código

Orionis sigue convenciones propias de estilo, alineadas con frameworks web modernos. Estos son los requisitos obligatorios para todo código:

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

Al desarrollar una extensión para 1.10.3, contrasta los nombres con el [código de esta versión](https://github.com/orionis-framework/framework/tree/v1.10.3/orionis). La [referencia de API publicada](https://api.orionis-framework.com/) puede describir una versión posterior. Actualiza conjuntamente definiciones, llamadas, búsquedas por nombre y dobles de prueba. Ejecuta la comprobación de nombres desde la raíz del repositorio del framework:

```bash
uv run --group dev python -m unittest tests.test_naming_conventions
```

### Ejemplo: clase con método

```python
class EmailService:
    """Envía notificaciones por correo electrónico."""

    def sendNotification(self, recipient: str, subject: str) -> bool:
        """
        Envía una notificación por correo electrónico.

        Parameters
        ----------
        recipient : str
            Dirección de correo del destinatario.
        subject : str
            Asunto del correo electrónico.

        Returns
        -------
        bool
            True si el envío fue exitoso, False en caso contrario.
        """
        return True
```

### Ejemplo: función independiente

```python
def parse_config_file(file_path: str, encoding: str = "utf-8") -> dict:
    """
    Lee y parsea un archivo de configuración.

    Parameters
    ----------
    file_path : str
        Ruta absoluta al archivo de configuración.
    encoding : str, optional
        Codificación del archivo. Por defecto es 'utf-8'.

    Returns
    -------
    dict
        Diccionario con los pares clave-valor de la configuración.
    """
    return {}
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

```python
class DatabaseClient:
    """Guarda la base de datos seleccionada por la aplicación."""

    def __init__(self, database: str) -> None:
        """
        Inicializa el cliente de base de datos.

        Parameters
        ----------
        database : str
            Nombre de la base de datos que se utilizará.

        Returns
        -------
        None
            Guarda el nombre de la base de datos para operaciones posteriores.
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

En 1.10.3, el flujo de CI del repositorio ejecuta Ruff y el lanzador de pruebas. Los ajustes de SonarLint de esta página se pueden utilizar para revisión local. [CI del framework en 1.10.3](https://github.com/orionis-framework/framework/blob/v1.10.3/.github/workflows/test.yml).

### Ruff

Configura tu entorno para ejecutar Ruff y corrige cualquier advertencia antes de enviar tu contribución:

```bash
uv run ruff check ./orionis/ --statistics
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

```python
def metodo_complejo(valor: str) -> None:  # NOSONAR
    # Lógica compleja que requiere excepción documentada
    ...
```

:::caution[Precaución]
Considera aumentar el umbral de complejidad solo si es estrictamente necesario y justificado por la naturaleza del problema. Documenta la razón en un comentario o en la descripción del PR.
:::

---

¡Gracias por contribuir a Orionis Framework! Tu colaboración ayuda a mejorar la calidad y la experiencia de desarrollo para toda la comunidad.
