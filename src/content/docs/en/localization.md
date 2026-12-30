---
title: "Introduction to localization"
description: "Translate messages, select locales, and share JSON resources between the Lang facade, application dependencies, and views."
editUrl: true
lastUpdated: false
---

Localization lets your application display a message in different languages without repeating text in every controller or template. Orionis loads JSON files, resolves keys, applies replacements, and selects plural forms through a shared translator.

The `orionis/localization` component is the translation engine. Views use it through Jinja globals, and the same service is available in controllers, commands, and other application services.

## Your first translation

Use the translator and catalogs already configured by your application. Add the following UTF-8 entries under its current `app.language_path`; the `resources/lang` paths illustrate the default only. Merge keys into existing files and choose another group name if `quickstart` is already used, updating the controller key consistently.

In `resources/lang/en/quickstart.json`:

```json
{
  "greeting": "Hello :name"
}
```

In `resources/lang/es/quickstart.json`:

```json
{
  "greeting": "Hola :name"
}
```

The `quickstart.greeting` key combines the filename and its entry. With the default configuration, Orionis looks for these resources in `resources/lang`, relative to the project root.

Save `app/http/controllers/quick_translation_controller.py`:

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

In `routes/api.py`, loaded by your existing `app.withRouting(api="routes/api.py", ...)` configuration:

```python
from app.http.controllers.quick_translation_controller import QuickTranslationController
from orionis.support.facades import Route

Route.get("/hello/{language:slug}", [QuickTranslationController, "show"])
```

Integrate the action into the API file your application already registers and preserve its other routes. If the required context is genuinely missing, review [HTTP registration](/en/http/routing) before adding that single registration. The current server loads the change through the project's normal reload; `route:list` below is only optional inventory verification.

```shell
uv run orionis route:list
```

On the application's current origin, `GET /hello/es` returns `{"message":"Hola Ada"}` and `GET /hello/en` returns `{"message":"Hello Ada"}` with these entries. The action's `en`/`es` allowlist is an example policy: align it with your application's supported languages. An excluded well-formed code such as `fr` returns `422` here. The `slug` converter checks the segment format; the API filename adds no URL prefix.

`Lang.get()` is **synchronous**: do not await it, even inside an asynchronous action. The first lookup for a locale may read its files; subsequent calls use its in-memory map. A registered empty string is also a valid translation. Fallback resolves missing keys. Catalog loading errors propagate.

Merge these settings into the existing bootstrap. Keep a single application creation step.

```python
from orionis.foundation.contracts.application import IApplication


def configure(app: IApplication):
    return app.withRouting(web="routes/web.py")
```

## Three ways to use the same translator

| Entry point | API | When to use it |
| --- | --- | --- |
| Application code with booted providers | `Lang.get("quickstart.greeting", locale="es", name="Ada")` | Access through the public facade. |
| Constructor or method resolved by the container | `ITranslator` and `translator.get(...)` | Declare a service or controller dependency. |
| Template inside `resources/views` | `{{ trans("quickstart.greeting", locale=page_language, name="Ada") }}` | Translate during rendering with the language passed in context. |

Import the facade with `from orionis.support.facades import Lang`. Import the contract from `orionis.localization.contracts.translator`. The view provider registers `trans`, `__`, `choice`, `locale`, and `locales` globals. See [Facade, injection, and views](/en/localization/application-and-views) for complete examples of each approach.

To send a selected set of public translations to a frontend, use [`Lang.catalog(("ui",), locale="es")`](/en/localization/messages-and-locales#public-catalog). The [Inertia integration](/en/inertia/configuration) uses this API for the optional `i18n` page property.

```jinja
{{ trans("quickstart.greeting", locale="es", name="Ada") }}
```

```python
from orionis.support.facades import Lang


def public_messages():
    return Lang.catalog(("ui",), locale="es")
```

## Application locale and request locale

The `app` section defines `locale`, `fallback_locale`, and `language_path`, using core defaults and environment variables even when an editable `config/app.py` is absent. The active locale belongs to the translator shared by the application and process. It is not automatically selected from `Accept-Language`, a URL, or a session.

When a request selects a language, validate it against your application's supported languages and pass it as `locale=` to each translation. Use a variable such as `page_language` in views. `setLocale()` changes shared state and can affect other concurrent requests.

The fallback is a configured locale used for missing keys. There is no inferred regional chain: `es-CO` does not imply trying `es`. [Files, locales, and configuration](/en/localization/messages-and-locales) explains actual formats and settings.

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

## How a message is resolved

```mermaid
flowchart TD
    accTitle: Translation lookup in Orionis
    accDescr: The translator checks the explicit or active locale, uses the fallback for a missing key, then applies plural selection and replacements to the resolved text.
    A["Lang, ITranslator, or view global"] --> B["Choose explicit or active locale"]
    B --> C["Locale map in memory; load JSON on a miss"]
    C --> D{"Does the key exist"}
    D -->|Yes| G["Translation line"]
    D -->|No| E["Look in the fallback, when different"]
    E --> F{"Does it exist in the fallback"}
    F -->|Yes| G
    F -->|No| H["Missing handler or original key"]
    H --> G
    G --> I["get: text; choice: select plural segment"]
    I --> J["Replace placeholders"]
    J --> K["Return str to code or template"]
```

Translations are text. The translator does not escape HTML, automatically format dates or currencies, or apply ICU/CLDR plural rules. For an HTML view, escaping is the view engine's responsibility.

The default cache retains up to 256 locale maps per repository. Empty maps expire after 30 seconds. Maps containing messages remain until eviction or invalidation. `Lang.reload()` invalidates entries in the current process, and the next access reads them again. Loading is synchronous. Preparing known locales before serving traffic can avoid cold reads during a request. See the files and locales guide for limits, errors and deployments with multiple workers.

```python
from orionis.localization.contracts.translator import ITranslator


def reload_spanish(translator: ITranslator):
    translator.reload("es")
    return translator.get("quickstart.greeting", locale="es", name="Ada")
```

## Guide roadmap

- [Files and locales](/en/localization/messages-and-locales): grouped or literal JSON, directories, precedence, and configuration.
- [Messages and plurals](/en/localization/translating-content): `get`, `has`, replacements, fallback, and `choice` selectors.
- [Facade, injection, and views](/en/localization/application-and-views): controllers, services, templates, and date formatting with an explicit locale and timezone.

For HTML page composition, continue with [Views](/en/views).
