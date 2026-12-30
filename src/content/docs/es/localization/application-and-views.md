---
title: "Fachada, inyección y vistas"
description: "Traduce desde controladores, servicios y plantillas con Lang e ITranslator, seleccionando el idioma sin alterar el estado de otras solicitudes."
editUrl: true
lastUpdated: false
---

La fachada `Lang`, el contrato `ITranslator` y los helpers de las vistas utilizan el mismo traductor configurado por la aplicación. Elige la forma de acceso que convenga a cada componente: la fachada para llamadas directas, la inyección para declarar dependencias y los helpers para traducir al renderizar HTML.

## Preparar los mensajes

Crea estos dos archivos JSON UTF-8. Si ya existen, incorpora las claves sin eliminar las demás. La ubicación parte de `app.language_path`; los ejemplos utilizan su valor predeterminado, `resources/lang/`.

`resources/lang/en/dashboard.json`:

```json
{
  "title": "Reports",
  "welcome": "Hello :name",
  "reports": "{0} No reports|{1} One report|[2,*] :count reports"
}
```

`resources/lang/es/dashboard.json`:

```json
{
  "title": "Informes",
  "welcome": "Hola :name",
  "reports": "{0} No hay informes|{1} Un informe|[2,*] :count informes"
}
```

Las claves resultantes son `dashboard.title`, `dashboard.welcome` y `dashboard.reports`. El traductor recibe el nombre de la clave, no la ruta del archivo. La estructura de archivos, el descubrimiento de idiomas y el fallback se explican en [Mensajes e idiomas](/es/localization/messages-and-locales); los reemplazos y plurales, en [Traducir contenido](/es/localization/translating-content).

## Usar la fachada Lang

Importa la fachada desde el módulo que la expone:

```python
from orionis.support.facades import Lang
```

Después del arranque de la aplicación, `Lang.get()` devuelve una cadena y `Lang.choice()` selecciona el mensaje plural. Ambas llamadas son síncronas: no llevan `await`, aunque el controlador sea asíncrono. La fachada requiere que el provider de localización haya iniciado; importar `Lang` en un script aislado no configura una aplicación.

Si necesitas la instancia, `await Lang.resolve()` devuelve el mismo traductor que el contenedor resuelve como `ITranslator`. Ese `await` pertenece a la resolución del servicio, no a la traducción.

Crea `app/http/controllers/localized_greeting_controller.py`:

```python
from orionis.http import JSONResponse, response
from orionis.http.base import BaseController
from orionis.support.facades import Lang


class LocalizedGreetingController(BaseController):
    """Return localized greeting data through the language facade."""

    async def __call__(self, language: str) -> JSONResponse:
        """
        Translate the greeting for an application-supported language.

        Parameters
        ----------
        language : str
            Language supplied by the route.

        Returns
        -------
        JSONResponse
            Localized greeting or an unsupported-language response.
        """
        if language not in ("en", "es"):
            return response.json({"error": "Unsupported language"}, status_code=404)

        return response.json(
            {
                "language": language,
                "greeting": Lang.get("dashboard.welcome", locale=language, name="Ada"),
                "reports": Lang.choice("dashboard.reports", 3, locale=language),
            },
            headers={"Content-Language": language},
        )
```

El ejemplo acepta únicamente `en` y `es`, definidos como idiomas admitidos por esta aplicación. `GET /greeting/es` devuelve `{"language":"es","greeting":"Hola Ada","reports":"3 informes"}`. Un idioma no admitido produce 404 antes de consultar las traducciones.

El argumento `locale=` selecciona el idioma de cada llamada. La validación sintáctica del framework impide códigos malformados, pero no exige que el idioma tenga archivos ni que tu aplicación lo admita. Por eso el endpoint comprueba su propia lista.

```python
from orionis.support.facades import Lang


async def resolved_locale():
    translator = await Lang.resolve()
    return translator.getLocale()
```

## Inyección por constructor y por método

El contrato completo se importa desde `orionis.localization.contracts.translator`. El provider ya lo enlaza a la instancia compartida: no necesitas registrar otro binding para usar la configuración estándar.

Crea `app/http/controllers/localized_report_controller.py`:

```python
from orionis.http import HTMLResponse, JSONResponse, Response, response
from orionis.http.base import BaseController
from orionis.localization.contracts.translator import ITranslator
from orionis.support.facades import View


class LocalizedReportController(BaseController):
    """Render reports with constructor and action dependencies."""

    def __init__(self, translator: ITranslator) -> None:
        """
        Retain the application's shared translator.

        Parameters
        ----------
        translator : ITranslator
            Translator resolved by the application container.

        Returns
        -------
        None
            Store the translation dependency.
        """
        self.translator: ITranslator = translator

    async def show(self, language: str) -> Response:
        """
        Render the report page in a supported language.

        Parameters
        ----------
        language : str
            Language supplied by the route.

        Returns
        -------
        Response
            Localized HTML or an unsupported-language response.
        """
        if language not in ("en", "es"):
            return response.text("Unsupported language", status_code=404)

        rendered: HTMLResponse = await View.make(
            "reports.localized",
            page_language=language,
            supported_languages=("en", "es"),
            title=self.translator.get("dashboard.title", locale=language),
            display_name="Ada",
            report_count=3,
        )
        rendered.setHeader("Content-Language", language)
        return rendered

    async def summary(
        self,
        language: str,
        translator: ITranslator,
    ) -> JSONResponse:
        """
        Translate report data using an action-injected translator.

        Parameters
        ----------
        language : str
            Language supplied by the route.
        translator : ITranslator
            Shared translator resolved for this action.

        Returns
        -------
        JSONResponse
            Localized summary or an unsupported-language response.
        """
        if language not in ("en", "es"):
            return response.json({"error": "Unsupported language"}, status_code=404)

        return response.json(
            {
                "language": language,
                "title": translator.get("dashboard.title", locale=language),
                "reports": translator.choice("dashboard.reports", 3, locale=language),
            },
            headers={"Content-Language": language},
        )
```

En `show()`, el contenedor construye el controlador y resuelve `ITranslator` para `__init__()`. La dependencia queda disponible como `self.translator`. En `summary()`, el contenedor proporciona `ITranslator` al invocar la acción: el parámetro `language` procede de la ruta y `translator` se resuelve por su anotación de tipo.

Estas dos formas acceden al mismo servicio; no crean traductores con idiomas independientes. `show()` devuelve HTML y `summary()` JSON, pero la traducción sigue siendo la misma operación síncrona. El `await` del primer método corresponde al renderizado de la vista.

Las anotaciones no inyectan dependencias cuando llamas un método directamente en Python. Si ejecutas `controller.summary(...)` por tu cuenta, debes proporcionar sus argumentos; la resolución automática ocurre cuando interviene el contenedor.

## Registrar las rutas

Agrega estas definiciones a `routes/web.py` conservando sus rutas existentes:

```python
from app.http.controllers.localized_greeting_controller import LocalizedGreetingController
from app.http.controllers.localized_report_controller import LocalizedReportController
from orionis.support.facades import Route


Route.get("/greeting/{language:str}", LocalizedGreetingController)

Route.get(
    "/reports/{language:str}",
    [LocalizedReportController, "show"],
).name("localized.reports")

Route.get(
    "/report-summary/{language:str}",
    [LocalizedReportController, "summary"],
)
```

El archivo debe estar registrado como `web` en la configuración de rutas de tu proyecto. El nombre `localized.reports` permite construir los enlaces del selector de idioma. Estos endpoints no cambian el locale compartido: el parámetro de ruta únicamente llega a la acción.

Puedes comprobar `/greeting/en`, `/greeting/es`, `/reports/en`, `/reports/es` y `/report-summary/es`. La ruta `/reports/fr` devuelve 404 con esta lista de idiomas. Para exponer el endpoint JSON como API, registra su definición en tu archivo de rutas API y utiliza el prefijo configurado allí; el tipo de traductor no depende del contexto de la ruta.

Utiliza el origen HTTP existente de la aplicación para invocar estas acciones tras su recarga habitual. La consulta del inventario siguiente es opcional; no se necesita otro proceso servidor.

```shell
uv run orionis route:list
```

## Traducir desde las vistas

Crea `resources/views/reports/localized.html`:

```html
<!doctype html>
<html lang="{{ page_language }}">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{ title }}</title>
  </head>
  <body>
    <nav aria-label="Language">
      {% for code in locales() %}
        {% if code in supported_languages %}
          <a href="{{ route('localized.reports', language=code) }}"
             lang="{{ code }}"
             {% if code == page_language %}aria-current="page"{% endif %}>
            {{ code | upper }}
          </a>
        {% endif %}
      {% endfor %}
    </nav>

    <h1>{{ trans("dashboard.title", locale=page_language) }}</h1>
    <p>{{ __("dashboard.welcome", locale=page_language, name=display_name) }}</p>
    <p>{{ choice("dashboard.reports", report_count, locale=page_language) }}</p>
  </body>
</html>
```

En `/reports/es`, el título y el encabezado muestran `Informes`, el saludo muestra `Hola Ada` y el último párrafo muestra `3 informes`. El controlador pasa `page_language` para ese renderizado; cada helper recibe ese valor de forma explícita.

| Helper | Resultado | Uso en esta página |
|---|---|---|
| `trans(key, locale=None, **replace)` | Cadena traducida. | Título mediante `trans("dashboard.title", locale=page_language)`. |
| `__(key, locale=None, **replace)` | Alias del mismo callable de `trans`. | Saludo con `name=display_name`. |
| `choice(key, count, locale=None, **replace)` | Cadena pluralizada. | Cantidad de informes con `report_count`. |
| `locale()` | Locale activo compartido del traductor. | Consultar el valor predeterminado, no el idioma seleccionado por esta ruta. |
| `locales()` | Tupla ordenada de códigos con fuentes de traducción. | Enumerar recursos descubiertos y filtrar por la lista admitida. |

Los cinco helpers son funciones síncronas. Se utilizan normalmente con `{{ ... }}` dentro del entorno asíncrono de vistas; no se escribe `await` en Jinja. `trans` y `__` traducen del mismo modo: elige una convención para tus plantillas.

### Idioma de la página frente al locale de la aplicación

`locale()` no cambia cuando pasas `locale="es"` a una traducción. Por ejemplo, con `APP_LOCALE=en`, este fragmento puede mostrar `en` aunque la página se haya traducido al español:

```html
<p>Application default: {{ locale() }}</p>
<p>Page language: {{ page_language }}</p>
```

Usa un nombre como `page_language` o `selected_language` para tu variable de contexto. Pasar `locale=language` a `View.make()` crearía una variable llamada `locale` que oculta la función global `locale()`; no selecciona automáticamente el idioma de los helpers.

El selector del ejemplo usa la intersección entre `locales()` y `supported_languages`. Encontrar un archivo para un idioma no garantiza que sus mensajes estén completos ni que ese idioma deba estar habilitado para el producto.

### Variables, HTML y escape

Los reemplazos se proporcionan como argumentos nombrados, por ejemplo `name=display_name`. El traductor sustituye texto y devuelve `str`: no escapa HTML ni devuelve `Markup`. El escape se aplica después al insertar esa cadena en una plantilla con autoescape habilitado.

Si `display_name` contiene `<b>Ada</b>`, el saludo se muestra como texto con esas etiquetas, no como un elemento en negrita. Conserva las etiquetas en la plantilla y traduce sus textos. No añadas `|safe` a mensajes que contienen datos de usuarios; cambiar el escape afecta al mensaje completo. Consulta [Configuración de vistas](/es/views/configuration-and-cache) para el ajuste `autoescape`.

## Seleccionar el idioma sin alterar otras solicitudes

El provider registra un único traductor por aplicación. `Lang.setLocale()` e `ITranslator.setLocale()` modifican su estado compartido, visible para las demás tareas del proceso. No los uses para seleccionar el idioma de una solicitud concurrente.

En los ejemplos, la acción valida `language` y lo pasa como `locale=` a cada traducción y como `page_language` al renderizado. La misma regla se aplica si tu aplicación obtiene el idioma de una preferencia de usuario, un encabezado o un parámetro: decide y valida ese valor en la aplicación, luego pásalo de forma explícita.

Ni el nombre del parámetro de ruta ni un encabezado del cliente seleccionan por sí solos el idioma de este código. Además, pasar un locale explícito no cambia el fallback configurado ni crea una cadena automática entre idiomas regionales.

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

### Fechas, idioma y zona horaria

El idioma de un catálogo, el locale usado para nombres de meses y la zona horaria son decisiones distintas. `app.locale` inicializa tanto el traductor como el locale de fechas durante el arranque; por eso debe ser admitido también por Pendulum. Un catálogo regional propio puede utilizarse con `locale=` sin convertirlo en el valor global de la aplicación.

`Lang.setLocale()` no actualiza los valores de configuración ni el locale de `DateTime`. `DateTime.formatLocal()` utiliza la zona y el idioma de fechas configurados por la aplicación. Para formatear un instante para un usuario, elige explícitamente la zona y un locale de fechas admitido:

```python
from orionis.support.facades import DateTime


instant = "2026-01-02T02:00:00+00:00"
local = DateTime.parse(instant, tz="America/Bogota")
pattern = "D MMMM YYYY HH:mm"

assert local.format(pattern, locale="es") == "1 enero 2026 21:00"
assert local.format(pattern, locale="en") == "1 January 2026 21:00"
```

El offset de entrada identifica un instante; convertirlo a Bogotá cambia aquí la fecha al día anterior. Una fecha sin offset representa una hora local en la zona seleccionada. Pasar `locale=` a `.format()` no modifica el traductor ni los valores compartidos. Los globals `now()` y `today()` usan la zona de la aplicación, no `page_language`. Consulta la [API de fechas y horas](/es/utilities/extensions/runtime-utilities#api-de-fechas-y-horas) para otras operaciones de `DateTime`.

```python
from orionis.support.facades import DateTime


def local_dates(app):
    now = DateTime.now()
    return app.config("app.locale"), DateTime.formatLocal(now), DateTime.today()
```

## Servicios y otros puntos de entrada

La traducción no está limitada a HTTP. Un servicio resuelto por la aplicación puede recibir `ITranslator` por constructor o por método. La fachada también está disponible dentro de una aplicación iniciada, aunque la operación no produzca una respuesta HTTP.

Este ejemplo permite obtener un asunto traducido desde una tarea de aplicación. Guárdalo en `app/services/report_notification.py`:

```python
from orionis.foundation.contracts.application import IApplication
from orionis.localization.contracts.translator import ITranslator


class ReportNotification:
    """Build translated notification subjects without an HTTP request."""

    def subject(
        self,
        translator: ITranslator,
        language: str,
        count: int,
    ) -> str:
        """
        Translate the report quantity for the selected language.

        Parameters
        ----------
        translator : ITranslator
            Shared translator resolved by the container.
        language : str
            Application-supported language selected by the caller.
        count : int
            Report quantity to pluralize.

        Returns
        -------
        str
            Translated notification subject.
        """
        return translator.choice("dashboard.reports", count, locale=language)


async def build_notification_subject(app: IApplication) -> str:
    """
    Invoke the notification service through a booted application.

    Parameters
    ----------
    app : IApplication
        Application whose providers have completed startup.

    Returns
    -------
    str
        Spanish report subject returned by the injected service.
    """
    notification = await app.make(ReportNotification)
    return await app.call(
        notification,
        "subject",
        language="es",
        count=3,
    )
```

`build_notification_subject(app)` recibe una aplicación ya iniciada y devuelve `3 informes` cuando se espera su resultado. `app.make()` obtiene el servicio y `app.call()` invoca el método proporcionando `ITranslator`; `language` y `count` se pasan explícitamente. Esas operaciones del contenedor son asíncronas, mientras que `translator.choice()` sigue siendo síncrona.

Puedes reutilizar el servicio en comandos, tareas o componentes MCP que se ejecuten mediante la aplicación. Cada punto de entrada mantiene su propia API de ejecución y respuesta; no es necesario simular una petición HTTP para traducir un mensaje. Al construir el servicio manualmente, proporciona sus dependencias o invócalo mediante el contenedor como en el ejemplo.

El controlador o servicio anterior es suficiente para el uso en la aplicación. El comando completo siguiente es una integración/comprobación CLI opcional: añádelo solo si resulta útil y su archivo está libre, o invoca el servicio desde un comando existente. Su dispatcher nativo proporciona la aplicación y contenedor actuales.

```python
"""Print a translated subject using the application's existing services."""

from app.services.report_notification import build_notification_subject
from orionis.console.base import BaseCommand
from orionis.foundation.contracts.application import IApplication


class TranslateSubjectCommand(BaseCommand):
    """Invoke the notification service through the current application."""

    signature: str = "docs:translate-subject"
    description: str = "Print a translated report subject."
    timestamps: bool = False

    async def handle(self, app: IApplication) -> int:
        """Use the booted application's container to build the subject.

        Parameters
        ----------
        app : IApplication
            Existing application started by the native console dispatcher.

        Returns
        -------
        int
            Zero after printing the translated subject.
        """
        self.writeLine(await build_notification_subject(app))
        return 0
```

```shell
uv run orionis docs:translate-subject
```

El comando imprime `3 informes` con los catálogos declarados antes. El servidor HTTP y el CLI son procesos independientes, pero cargan la configuración del mismo proyecto. El dispatcher controla el arranque y cierre de providers; un comando o controlador no debe llamar `app.boot()`, `app.aclose()` ni `asyncio.run()`.

Solo una prueba de integración que controle su propia aplicación recién creada debe dirigir este ciclo de vida.

```python
from orionis.foundation.contracts.application import IApplication


async def test_locale(app: IApplication):
    await app.boot()
    try:
        return app.config("app.locale")
    finally:
        await app.aclose()
```

## Alcance de la configuración

La fachada, los controladores y las vistas comparten configuración, handler de claves ausentes y caché de traducciones del mismo proceso. Elegir otro estilo de acceso no aísla ese estado. Las llamadas pueden leer archivos en el primer acceso a un idioma porque el repositorio carga los mensajes de forma perezosa.

Cambiar `app.config(...)` después de construir el traductor no reconstruye su idioma, fallback ni ruta de catálogos. Recargar catálogos invalida mapas sin recrear ese servicio. Adopta cambios deliberados de configuración mediante el reinicio/despliegue habitual de la aplicación; las consultas y ejemplos que usan los ajustes actuales no necesitan reinicio. La invalidación tampoco se distribuye automáticamente entre workers.

Para configurar el locale inicial y la ubicación de los mensajes, continúa en [Mensajes e idiomas](/es/localization/messages-and-locales).

---

[Traducciones](/es/localization) · [Mensajes e idiomas](/es/localization/messages-and-locales) · [Traducir contenido](/es/localization/translating-content)
