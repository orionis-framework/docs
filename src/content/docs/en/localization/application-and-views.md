---
title: "Facade, injection, and views"
description: "Translate from controllers, services, and templates with Lang and ITranslator, selecting a language without changing other requests’ shared state."
editUrl: true
lastUpdated: false
---

The `Lang` facade, the `ITranslator` contract, and view helpers use the same translator configured by the application. Choose the access style that suits each component: the facade for direct calls, injection to declare dependencies, and helpers to translate while rendering HTML.

## Prepare the messages

Create these two UTF-8 JSON files. If they already exist, merge the keys without removing existing ones. Their location starts at `app.language_path`; these examples use its default, `resources/lang/`.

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

The resulting keys are `dashboard.title`, `dashboard.welcome`, and `dashboard.reports`. The translator receives a message key rather than a file path. File organization, locale discovery, and fallback are covered in [Messages and locales](/en/localization/messages-and-locales); replacements and plurals are explained in [Translating content](/en/localization/translating-content).

## Use the Lang facade

Import the facade from the module that exposes it:

```python
from orionis.support.facades import Lang
```

After application boot, `Lang.get()` returns a string and `Lang.choice()` selects a pluralized message. Both calls are synchronous: do not use `await`, even in an asynchronous controller. The facade requires the localization provider to have booted; importing `Lang` in a standalone script does not configure an application.

When you need the instance, `await Lang.resolve()` returns the same translator that the container resolves as `ITranslator`. That `await` resolves the service; it does not translate a message.

Create `app/http/controllers/localized_greeting_controller.py`:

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

The example accepts only `en` and `es`, defined as the languages supported by this application. `GET /greeting/es` returns `{"language":"es","greeting":"Hola Ada","reports":"3 informes"}`. An unsupported language produces a 404 before looking up translations.

The `locale=` argument selects the language for each call. The framework’s syntax validation rejects malformed locale codes, but does not require translation files to exist or your application to support the language. The endpoint therefore checks its own list.

```python
from orionis.support.facades import Lang


async def resolved_locale():
    translator = await Lang.resolve()
    return translator.getLocale()
```

## Constructor and method injection

Import the full contract from `orionis.localization.contracts.translator`. The provider already binds it to the shared instance: you do not need another binding to use the standard configuration.

Create `app/http/controllers/localized_report_controller.py`:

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

In `show()`, the container constructs the controller and resolves `ITranslator` for `__init__()`. The dependency remains available as `self.translator`. In `summary()`, the container supplies `ITranslator` when invoking the action: `language` comes from the route, while `translator` is resolved by its type annotation.

These two forms access the same service; they do not create translators with independent locales. `show()` returns HTML and `summary()` returns JSON, but translation remains the same synchronous operation. The first method’s `await` belongs to view rendering.

Annotations do not inject dependencies when you call a method directly in Python. If you execute `controller.summary(...)` yourself, supply its arguments; automatic resolution happens when the container invokes it.

## Register the routes

Add these definitions to `routes/web.py`, preserving its existing routes:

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

The file must be registered as `web` in your project’s routing configuration. The `localized.reports` name builds the language selector links. These endpoints do not change the shared locale: the route parameter only reaches the action.

You can check `/greeting/en`, `/greeting/es`, `/reports/en`, `/reports/es`, and `/report-summary/es`. With this supported-language list, `/reports/fr` returns 404. To expose the JSON endpoint as an API, register its definition in your API routes file and use the prefix configured there; the translator type does not depend on the route context.

Use the application's existing HTTP origin to invoke these actions after its usual reload. The route inventory query below is optional; no additional server process is required.

```shell
uv run orionis route:list
```

## Translate from views

Create `resources/views/reports/localized.html`:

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

At `/reports/es`, the title and heading display `Informes`, the greeting displays `Hola Ada`, and the last paragraph displays `3 informes`. The controller passes `page_language` for that render; each helper receives the value explicitly.

| Helper | Result | Use on this page |
|---|---|---|
| `trans(key, locale=None, **replace)` | Translated string. | Title with `trans("dashboard.title", locale=page_language)`. |
| `__(key, locale=None, **replace)` | Alias of the same callable as `trans`. | Greeting with `name=display_name`. |
| `choice(key, count, locale=None, **replace)` | Pluralized string. | Report quantity with `report_count`. |
| `locale()` | The translator’s shared active locale. | Inspect the default, rather than the language selected by this route. |
| `locales()` | Sorted tuple of locale codes with translation sources. | Enumerate discovered resources and filter by the supported list. |

All five helpers are synchronous functions. Use them normally with `{{ ... }}` in the asynchronous view environment; do not write `await` in Jinja. `trans` and `__` translate identically: choose a convention for your templates.

### Page language and application locale

`locale()` does not change when you pass `locale="es"` to a translation. For example, with `APP_LOCALE=en`, this fragment can display `en` even when the page has been translated into Spanish:

```html
<p>Application default: {{ locale() }}</p>
<p>Page language: {{ page_language }}</p>
```

Use a name such as `page_language` or `selected_language` for your context variable. Passing `locale=language` to `View.make()` creates a variable named `locale` that hides the global `locale()` function; it does not automatically select the helpers’ language.

The example selector uses the intersection of `locales()` and `supported_languages`. Finding a file for a locale does not guarantee that its messages are complete or that the product should enable that language.

### Variables, HTML, and escaping

Supply replacements as keyword arguments, such as `name=display_name`. The translator replaces text and returns `str`: it does not escape HTML or return `Markup`. Escaping happens later when that string is inserted into a template with autoescape enabled.

If `display_name` contains `<b>Ada</b>`, the greeting displays those tags as text rather than creating a bold element. Keep markup in the template and translate its text. Do not add `|safe` to messages containing user data; changing escaping affects the entire message. See [View configuration](/en/views/configuration-and-cache) for the `autoescape` setting.

## Select a language without changing other requests

The provider registers a single translator per application. `Lang.setLocale()` and `ITranslator.setLocale()` change its shared state, visible to other tasks in the process. Do not use them to select the language of a concurrent request.

In these examples, the action validates `language`, passes it as `locale=` to each translation, and supplies it as `page_language` to the render. The same rule applies if your application obtains a language from a user preference, header, or parameter: decide and validate that value in the application, then pass it explicitly.

Neither a route parameter’s name nor a client header selects the language of this code on its own. An explicit locale also does not change the configured fallback or create an automatic fallback chain between regional languages.

Use an isolated translator in a command. For concurrent requests pass the locale to each lookup.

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

### Dates, language, and timezone

A catalog language, the locale used for month names, and a timezone are separate choices. `app.locale` initializes both the translator and the date locale during startup, so Pendulum must support it too. A custom regional catalog can be selected through `locale=` without making it the application's global default.

`Lang.setLocale()` does not update application configuration or the `DateTime` locale. `DateTime.formatLocal()` uses the application's configured timezone and date locale. To format an instant for a user, explicitly select a timezone and a supported date locale:

```python
from orionis.support.facades import DateTime


instant = "2026-01-02T02:00:00+00:00"
local = DateTime.parse(instant, tz="America/Bogota")
pattern = "D MMMM YYYY HH:mm"

assert local.format(pattern, locale="es") == "1 enero 2026 21:00"
assert local.format(pattern, locale="en") == "1 January 2026 21:00"
```

The input offset identifies an instant. Converting it to Bogotá changes its date to the previous day here. A date without an offset represents wall-clock time in the selected timezone. Passing `locale=` to `.format()` changes neither the translator nor shared defaults. The `now()` and `today()` globals use the application's timezone, not `page_language`. See the [date and time API](/en/utilities/extensions/runtime-utilities#date-and-time-api) for other `DateTime` operations.

```python
from orionis.support.facades import DateTime


def local_dates(app):
    now = DateTime.now()
    return app.config("app.locale"), DateTime.formatLocal(now), DateTime.today()
```

## Services and other entry points

Translation is not limited to HTTP. A service resolved by the application can receive `ITranslator` through its constructor or a method. The facade is also available within a booted application, even when the operation does not produce an HTTP response.

This example obtains a translated notification subject from an application task. Save it as `app/services/report_notification.py`:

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

`build_notification_subject(app)` receives an already booted application and returns `3 informes` when awaited. `app.make()` obtains the service and `app.call()` invokes its method with `ITranslator`; `language` and `count` are supplied explicitly. Those container operations are asynchronous, while `translator.choice()` remains synchronous.

You can reuse the service in commands, tasks, or MCP components running through the application. Each entry point keeps its own execution and response APIs; you do not need to simulate an HTTP request to translate a message. When constructing the service manually, provide its dependencies or invoke it through the container as shown.

The controller or service above is sufficient for application usage. The complete command below is an optional CLI integration/check: add it only if that entry point is useful and the target file is free, or call the service from a command you already have. Its native dispatcher supplies the existing application and container.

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

The command prints `3 informes` using the catalogs declared earlier. The HTTP server and CLI have independent processes, but load the same project configuration. The dispatcher owns provider startup and shutdown; a command or controller must not call `app.boot()`, `app.aclose()` or `asyncio.run()`.

Only an integration test owning its own newly created application should drive this lifecycle directly.

```python
from orionis.foundation.contracts.application import IApplication


async def test_locale(app: IApplication):
    await app.boot()
    try:
        return app.config("app.locale")
    finally:
        await app.aclose()
```

## Configuration scope

The facade, controllers, and views share configuration, the missing-key handler, and the translation cache within the same process. Choosing another access style does not isolate that state. Calls may read files on first access to a locale because the repository loads messages lazily.

Changing `app.config(...)` after constructing the translator does not rebuild its locale, fallback or catalog path. Catalog reload invalidates maps without rebuilding that service. Adopt deliberate configuration changes through the existing application's restart/deployment procedure; lookups and examples that use its current settings need no restart. Invalidation is not automatically distributed across workers.

To configure the initial locale and message location, continue with [Messages and locales](/en/localization/messages-and-locales).

---

[Localization](/en/localization) · [Messages and locales](/en/localization/messages-and-locales) · [Translating content](/en/localization/translating-content)
