---
title: "Introducción a la localización"
description: "Traduce mensajes, selecciona idiomas y comparte los mismos recursos JSON entre la fachada Lang, las dependencias de la aplicación y las vistas."
editUrl: true
lastUpdated: false
---

La localización permite que tu aplicación muestre un mensaje en distintos idiomas sin repetir el texto en cada controlador o plantilla. Orionis carga archivos JSON, resuelve claves, aplica reemplazos y selecciona formas plurales mediante un traductor compartido.

El componente `orionis/localization` es el motor de traducciones. Las vistas lo utilizan a través de globals de Jinja, y el mismo servicio está disponible en controladores, comandos y otros servicios de la aplicación.

## Tu primera traducción

Utiliza el traductor y catálogos ya configurados por tu aplicación. Añade las entradas UTF-8 siguientes bajo su `app.language_path` actual; las rutas `resources/lang` solo ilustran el valor predeterminado. Combina las claves con los archivos existentes y elige otro grupo si `quickstart` ya se utiliza, ajustando también la clave del controlador.

En `resources/lang/en/quickstart.json`:

```json
{
  "greeting": "Hello :name"
}
```

En `resources/lang/es/quickstart.json`:

```json
{
  "greeting": "Hola :name"
}
```

La clave `quickstart.greeting` combina el nombre del archivo y su entrada. Con la configuración predeterminada, Orionis busca estos recursos en `resources/lang`, relativo a la raíz del proyecto.

Guarda `app/http/controllers/quick_translation_controller.py`:

```python
from orionis.http import JSONResponse, response
from orionis.support.facades import Lang


class QuickTranslationController:
    """Serve greetings in the application's supported languages."""

    async def show(self, language: str) -> JSONResponse:
        """
        Translate a greeting using the explicitly selected locale.

        Parameters
        ----------
        language : str
            Language code supplied by the route.

        Returns
        -------
        JSONResponse
            Localized greeting, or a rejection for an unsupported code.
        """
        if language not in {"en", "es"}:
            return response.json(
                {"message": "Unsupported language."},
                status_code=422,
            )

        return response.json(
            {
                "message": Lang.get(
                    "quickstart.greeting",
                    locale=language,
                    name="Ada",
                ),
            },
            headers={"Content-Language": language},
        )
```

En `routes/api.py`, cargado mediante la configuración existente `app.withRouting(api="routes/api.py", ...)`:

```python
from app.http.controllers.quick_translation_controller import QuickTranslationController
from orionis.support.facades import Route

Route.get("/hello/{language:slug}", [QuickTranslationController, "show"])
```

Integra la acción en el archivo API que tu aplicación ya registra y conserva sus demás rutas. Si realmente falta el contexto necesario, revisa el [registro HTTP](/es/http/routing) antes de añadir ese registro puntual. El servidor actual incorpora el cambio mediante la recarga habitual del proyecto; `route:list` solo es una comprobación opcional del inventario.

```shell
uv run orionis route:list
```

En el origen actual de la aplicación, `GET /hello/es` devuelve `{"message":"Hola Ada"}` y `GET /hello/en`, `{"message":"Hello Ada"}` con estas entradas. La lista `en`/`es` es una política de ejemplo: alinéala con los idiomas admitidos por tu aplicación. Un código bien formado excluido, como `fr`, devuelve `422` aquí. El convertidor `slug` comprueba el formato del segmento; el nombre del archivo API no añade prefijo a la URL.

`Lang.get()` es **síncrono**: no se espera con `await`, aunque se llame desde una acción asíncrona. El primer acceso a un idioma puede leer sus archivos; después se utiliza su mapa en memoria. Una cadena vacía registrada también es una traducción válida. El fallback resuelve claves ausentes; los errores al cargar un catálogo se propagan.

Integra los ajustes en el arranque existente. Conserva una única creación de la aplicación.

```python
from orionis.foundation.contracts.application import IApplication


def configure(app: IApplication):
    return app.withRouting(web="routes/web.py")
```

## Tres formas de utilizar el mismo traductor

| Punto de uso | API | Cuándo utilizarla |
| --- | --- | --- |
| Código de aplicación con providers iniciados | `Lang.get("quickstart.greeting", locale="es", name="Ada")` | Acceso mediante la fachada pública. |
| Constructor o método resuelto por el contenedor | `ITranslator` y `translator.get(...)` | Declarar la dependencia del servicio o controlador. |
| Plantilla dentro de `resources/views` | `{{ trans("quickstart.greeting", locale=page_language, name="Ada") }}` | Traducir durante el renderizado con el idioma recibido en el contexto. |

La fachada se importa con `from orionis.support.facades import Lang`. El contrato se importa desde `orionis.localization.contracts.translator`. Los globals `trans`, `__`, `choice`, `locale` y `locales` están registrados por el provider de vistas. Consulta [Fachada, inyección y vistas](/es/localization/application-and-views) para ejemplos completos de cada alternativa.

Para enviar al frontend un conjunto de traducciones públicas, usa [`Lang.catalog(("ui",), locale="es")`](/es/localization/messages-and-locales#public-catalog). La [integración con Inertia](/es/inertia/configuration) utiliza esta API para la propiedad opcional `i18n` de la página.

```jinja
{{ trans("quickstart.greeting", locale="es", name="Ada") }}
```

```python
from orionis.support.facades import Lang


def public_messages():
    return Lang.catalog(("ui",), locale="es")
```

## Idioma de la aplicación e idioma de una petición

La sección `app` establece `locale`, `fallback_locale` y `language_path`, con valores del core y sus variables de entorno aunque no exista un archivo editable `config/app.py`. El idioma activo pertenece al traductor compartido por aplicación y proceso; no se selecciona automáticamente a partir de `Accept-Language`, la URL o una sesión.

Cuando una petición elige su idioma, valídalo según los idiomas que tu aplicación ofrece y pásalo como `locale=` a cada traducción. En las vistas utiliza una variable como `page_language`. `setLocale()` cambia el estado compartido y puede afectar a otras peticiones concurrentes.

El fallback es un idioma configurado para claves ausentes. No se deduce una cadena regional: `es-CO` no implica probar `es`. Los formatos y valores reales están en [Archivos, idiomas y configuración](/es/localization/messages-and-locales).

Usa un traductor aislado en un comando. En solicitudes concurrentes pasa el idioma a cada consulta.

```python
from orionis.localization.contracts.translator import ITranslator


def spanish_preview(translator: ITranslator):
    previous = translator.getLocale()
    try:
        translator.setLocale("es")
        return translator.get("quickstart.greeting", name="Ada")
    finally:
        translator.setLocale(previous)
```

## Cómo se resuelve un mensaje

```mermaid
flowchart TD
    accTitle: Resolución de una traducción en Orionis
    accDescr: El traductor consulta el idioma explícito o activo, utiliza el fallback ante una clave ausente y aplica pluralización y reemplazos al texto resuelto.
    A["Lang, ITranslator o global de vista"] --> B["Elegir locale explícito o activo"]
    B --> C["Mapa del idioma en memoria; cargar JSON si falta"]
    C --> D{"Existe la clave"}
    D -->|Sí| G["Línea de traducción"]
    D -->|No| E["Buscar en el fallback, si es distinto"]
    E --> F{"Existe en el fallback"}
    F -->|Sí| G
    F -->|No| H["Handler missing o clave original"]
    H --> G
    G --> I["get: texto; choice: seleccionar segmento plural"]
    I --> J["Sustituir placeholders"]
    J --> K["Devolver str al código o a la plantilla"]
```

Las traducciones son texto. El traductor no escapa HTML, no formatea automáticamente fechas o monedas y no aplica reglas plurales ICU/CLDR. En una vista HTML, el escape corresponde al motor de vistas.

La caché predeterminada conserva hasta 256 mapas por repositorio. Los mapas vacíos expiran a los 30 segundos; los que contienen mensajes permanecen hasta su expulsión o invalidación. `Lang.reload()` invalida entradas del proceso actual y la lectura ocurre en el siguiente acceso. La carga es síncrona: preparar los idiomas conocidos antes de atender tráfico puede evitar lecturas frías durante una petición. Consulta la guía de archivos e idiomas para límites, errores y despliegues con varios workers.

```python
from orionis.localization.contracts.translator import ITranslator


def reload_spanish(translator: ITranslator):
    translator.reload("es")
    return translator.get("quickstart.greeting", locale="es", name="Ada")
```

## Recorrido de la guía

- [Archivos e idiomas](/es/localization/messages-and-locales): JSON agrupado o literal, directorios, precedencia y configuración.
- [Mensajes y plurales](/es/localization/translating-content): `get`, `has`, reemplazos, fallback y selectores de `choice`.
- [Fachada, inyección y vistas](/es/localization/application-and-views): uso desde controladores, servicios y plantillas, y formato de fechas con un locale y zona explícitos.

Para componer páginas HTML, continúa con [Vistas](/es/views).
