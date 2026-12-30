---
title: "Introducción a las vistas"
description: "Crea páginas HTML con plantillas, variables y layouts; conoce el renderizado asíncrono, los helpers y la caché del motor de vistas de Orionis."
editUrl: true
lastUpdated: false
---

Las vistas generan HTML en el servidor a partir de una plantilla y los datos que proporciona tu aplicación. Orionis integra Jinja2 con su contenedor, las respuestas HTTP, la sesión y los helpers del framework. El motor usa renderizado asíncrono y permite esperar callables asíncronos desde las plantillas sin escribir `await` en ellas.

Las plantillas de tu aplicación se crean por defecto en `resources/views`. El core aporta la configuración aunque no exista `config/view.py`; puedes crear ese archivo para personalizarla, como explica la [guía de configuración](/es/views/configuration-and-cache). Prepara las consultas y la autorización en el controlador o sus servicios y pasa a la plantilla los datos de presentación.

La [integración nativa de Vite con Jinja](/es/views/vite) carga JavaScript, estilos e imágenes desde el servidor de desarrollo o el manifiesto de producción.

Para una vista de Jinja, [instala desde npm el plugin de Vite para Orionis](/es/views/vite#instalar-desde-npm) y elige una entrada de JavaScript, [TypeScript](/es/views/vite#typescript) o [React con TSX](/es/views/vite#react-tsx). En una [página de Inertia](/es/inertia), Orionis ya inserta los recursos del cliente en el documento inicial.

## Tu primera página

Utiliza el archivo de rutas web y el servicio de vistas ya registrados por tu aplicación. Añade la acción de página a un controlador adecuado, conservando las rutas y middleware existentes. Solo si esta funcionalidad carece realmente de contexto web revisa su [registro puntual de rutas](/es/http/routing); un ejemplo de renderizado no exige regenerar el bootstrap.

Añade esta plantilla nueva bajo el directorio ya configurado en `view.paths`; `resources/views/pages/welcome.html` ilustra la ruta predeterminada. Conserva un archivo existente en esa ubicación o elige otro nombre de plantilla y actualiza la acción:

```jinja
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{ page_title }}</title>
</head>
<body>
    <h1>{{ page_title }}</h1>
    <ul>
        {% for feature in features %}
            <li>{{ feature }}</li>
        {% endfor %}
    </ul>
</body>
</html>
```

En `app/http/controllers/welcome_page_controller.py`:

```python
from orionis.http import HTMLResponse
from orionis.http.base import BaseController
from orionis.support.facades import View


class WelcomePageController(BaseController):
    """Serve the introductory welcome page."""

    async def __call__(self) -> HTMLResponse:
        """
        Render the welcome page with prepared presentation data.

        Returns
        -------
        HTMLResponse
            HTML containing the page title and framework features.
        """
        return await View.make(
            "pages.welcome",
            page_title="Welcome to Orionis",
            features=["Async rendering", "Layouts", "Template helpers"],
        )
```

Registra una ruta en `routes/web.py`, cargado por tu configuración existente `app.withRouting(web="routes/web.py", ...)`:

```python
from app.http.controllers.welcome_page_controller import WelcomePageController
from orionis.support.facades import Route

Route.get("/welcome-page", WelcomePageController)
```

El proceso HTTP existente atiende la acción nueva tras su recarga habitual. Opcionalmente comprueba el inventario de rutas desde la raíz del proyecto:

```shell
uv run orionis route:list
```

Abre `/welcome-page` en el origen actual de tu aplicación, conservando el prefijo de despliegue. Orionis localiza la plantilla elegida `pages/welcome.html`, añade `page_title` y `features`, y devuelve HTML. Los valores ordinarios se escapan con la configuración predeterminada; la aplicación conserva sus ajustes de vistas.

`pages.welcome` es un identificador de Orionis; `pages/welcome.html` es la ruta de la plantilla. Los puntos se convierten en directorios cuando el identificador no contiene `/`. Dentro de `extends`, `include` e `import` se usan los nombres de archivo de las plantillas. La [guía de plantillas](/es/views/template-language) explica esas diferencias.

Integra los ajustes en el arranque existente. Conserva una única creación de la aplicación.

```python
from orionis.foundation.contracts.application import IApplication


def configure(app: IApplication):
    return app.withRouting(web="routes/web.py")
```

## Respuesta HTTP o HTML como texto

| Necesidad | API | Resultado |
| --- | --- | --- |
| Devolver una página al navegador | `return await View.make("pages.welcome", **data)` | `HTMLResponse` con el HTML renderizado. |
| Utilizar el builder HTTP | `return await response.view("pages.welcome", **data)` | El mismo flujo de vistas. |
| Obtener el contenido para otro uso | `await engine.render("pages.welcome", data)` con `IViewEngine` inyectado | `str` con el HTML, sin crear una respuesta HTTP. |

`View.make()` y `response.view()` son síncronos y preparan un `PendingView`: el trabajo de renderizado ocurre al esperarlo. Su método `render()` también devuelve `HTMLResponse`; para obtener un string utiliza `IViewEngine`, importado desde `orionis.view.contracts.engine`. Cada espera vuelve a renderizar: prepara una vista pendiente por operación y conserva los datos de cada petición en su contexto. Los ejemplos completos de variables, controladores, cabeceras y HTML para guardar están en [Controladores y HTML](/es/views/rendering-templates).

```python
from orionis.http import response


async def welcome():
    pending = response.view("pages.welcome", name="Ada")
    return await pending.render()
```

## Organizar y extender las plantillas

Una estructura habitual es:

```text
resources/views/
├── layouts/base.html
├── pages/welcome.html
├── partials/navigation.html
└── macros/forms.html
```

Son directorios elegidos para organizar tus archivos, sin registros automáticos de componentes. Un layout define bloques; las páginas lo extienden, los parciales se incluyen y las macros encapsulan fragmentos reutilizables. Consulta [Plantillas y herencia](/es/views/template-language).

Con Jinja2 **3.1.6**, el entorno predeterminado incluye **56 filtros** —54 estándar y 2 de Orionis—, **37 nombres globales** —31 de Orionis y 6 estándar— y la extensión `{% csrf %}`. Los catálogos incluyen un ejemplo de cada filtro y global y señalan los servicios y contextos necesarios.

- [Filtros](/es/views/filters): transformaciones, formato, colecciones, JSON, Markdown y escape.
- [Globals y contexto](/es/views/globals): rutas, assets, sesión, formularios, traducciones y otros helpers.
- [Providers y extensiones](/es/views/providers-and-extensions): filtros, globals, tests y tags propios, registrados durante el arranque.

## Configuración y caché

La sección `view` configura dónde buscar plantillas, cuántas conservar en memoria, dónde guardar bytecode, cuándo recargar archivos y cómo escapar HTML. La caché de bytecode se crea por defecto en `storage/framework/views` y conserva plantillas compiladas, no el HTML final ni los datos de cada usuario.

La caché en memoria y la de disco son independientes. Usarlas reduce trabajo repetido de carga o compilación según la capa; no sustituye la generación de HTML con los datos de cada petición. La guía de [Configuración y caché](/es/views/configuration-and-cache) explica las opciones, sus valores reales y `uv run orionis clear:views`.

## Flujo de renderizado

```mermaid
flowchart TD
    accTitle: Renderizado de vistas en Orionis
    accDescr: El motor compartido transforma plantillas y contexto en HTML; la vista pendiente añade las opciones de respuesta HTTP.
    A["Petición HTTP"] --> B["Ruta y controlador"]
    B --> C["Preparar variables"]
    C --> D["View.make o response.view"]
    D --> E["PendingView: esperar el render"]
    E --> F["Motor y entorno compartido"]
    F --> G["Buscar plantilla y reutilizar o compilar"]
    G --> H["Renderizar con contexto, filtros y globals"]
    H --> M{"Quién solicitó el render"}
    M -->|PendingView| I["HTMLResponse y mutaciones pendientes"]
    I --> J["Enviar HTML al navegador"]
    C --> K["IViewEngine.render"]
    K --> F
    M -->|IViewEngine| L["String HTML para otros usos del motor"]
```

El renderizado async permite esperar callables asíncronos, pero no convierte automáticamente una función bloqueante en una operación no bloqueante. Ejecuta consultas y trabajo de negocio en servicios antes de renderizar, y mantén el entorno compartido estable durante las peticiones.

Utiliza plantillas de confianza y conserva el escape de los datos externos. `safe`, Markdown, JSON y los helpers de URL tienen contratos distintos; consulta sus límites en las guías de filtros y globals. El tag `{% csrf %}` lee el token de una sesión disponible: la emisión y verificación del token corresponden al middleware HTTP.

Las traducciones siguen disponibles desde los globals, con su documentación en [Traducciones](/es/localization). Para formatos HTTP, cookies o descargas, consulta [Respuestas](/es/http/responses).
