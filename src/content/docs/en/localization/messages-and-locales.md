---
title: "Files, locales, and configuration"
description: "Organize JSON files, configure locales, and understand translation key resolution and fallback in Orionis."
editUrl: true
lastUpdated: false
---

Orionis reads translations from UTF-8 JSON files and collects each locale's lines into a map of keys. You can combine literal source text keys with files grouped by responsibility. The default directory is `resources/lang/`, relative to the application root.

Work with your existing application's catalogs and preserve their entries. Every discovered JSON file must contain a valid object, including root files such as `en.json` or `es.json`. An empty catalog is `{}`; a zero-byte placeholder is invalid JSON and raises `TranslationSyntaxException` when that locale is loaded.

## Configure application locales

Read the application's effective `app.locale`, `app.fallback_locale` and `app.language_path` before adding messages. No configuration regeneration is required. The class below is a reference for those fields; edit only a setting you intend to change in the existing source, retaining its other options. `bootstrap:config app` is an optional helper only if an editable file is genuinely missing.

```python
from dataclasses import dataclass, field

from orionis.environment import Env
from orionis.foundation.config.app import App


@dataclass(frozen=True, kw_only=True)
class BootstrapApp(App):
    """Configure the application's initial translation settings."""

    locale: str = field(
        default_factory=lambda: Env.get("APP_LOCALE", "en"),
    )
    fallback_locale: str = field(
        default_factory=lambda: Env.get("APP_FALLBACK_LOCALE", "en"),
    )
    language_path: str = field(
        default_factory=lambda: Env.get("APP_LANGUAGE_PATH", "resources/lang/"),
    )
```

| Field | Environment variable | Default | Purpose |
| --- | --- | --- | --- |
| `locale` | `APP_LOCALE` | `"en"` | Initial active locale of the shared translator. |
| `fallback_locale` | `APP_FALLBACK_LOCALE` | `"en"` | Second locale queried when a key is missing. |
| `language_path` | `APP_LANGUAGE_PATH` | `"resources/lang/"` | Directory containing all locales. |

The following values illustrate the fields' format, not settings to copy over the running application's locale or catalog path:

```dotenv
APP_LOCALE=es
APP_FALLBACK_LOCALE=en
APP_LANGUAGE_PATH=resources/lang/
```

`language_path` accepts an absolute path or a path relative to `app.basePath`. Configuration validates these fields as nonempty strings; the translator also validates the locale code syntax during construction. Each code does not need existing files: a locale without sources produces an empty map and allows resolution to continue with the fallback.

If you do not use an application configuration dataclass defining these fields, you can supply them through the existing `withConfigApp(...)` call in `bootstrap/app.py`, before `app.create()`:

```python
app.withConfigApp(
    locale="es",
    fallback_locale="en",
    language_path="resources/lang/",
)
```

Keep the other options your application already uses in that same call. Programmatic values are merged before discovered dataclasses. A class in `config/app.py`, including its inherited fields, can replace them. When the project uses that file, configure its fields or environment variables rather than assuming `withConfigApp(...)` has higher priority. The manager builds the translator from the effective configuration at startup; changing it later does not rebuild an already resolved translator.

Merge these settings into the existing bootstrap. Keep a single application creation step.

```python
from orionis.foundation.contracts.application import IApplication


def configure(app: IApplication):
    app.withConfigApp(locale="es", fallback_locale="en", language_path="resources/lang/")
    return app.create()
```

## Create translation files

One possible layout is:

```text
resources/lang/
├── en.json
├── es.json
├── en/
│   ├── shop.json
│   └── validation.json
└── es/
    ├── shop.json
    └── validation.json
```

Create these files directly in the project. They are not Python modules and do not need initialization files. The loader looks for files with the `.json` extension; it does not interpret YAML, Python files, or Jinja templates as translation sources.

### Literal source text keys

Use `resources/lang/es.json` when you prefer translating the source text itself:

```json
{
  "Save changes": "Guardar cambios",
  "Welcome, :name": "Bienvenido, :name"
}
```

The full key is looked up, including spaces, punctuation, and capitalization. For example, `Lang.get("Save changes", locale="es")` returns `Guardar cambios`, and `Lang.get("Welcome, :name", locale="es", name="Ada")` returns `Bienvenido, Ada`.

### Grouped files and nested objects

Use `resources/lang/es/shop.json` to group related messages:

```json
{
  "welcome": "Bienvenido, :name",
  "account": {
    "title": "Tu cuenta",
    "updated": "Los datos se guardaron correctamente"
  },
  "cart": {
    "items": "{0} Tu carrito está vacío|{1} Tienes un artículo|[2,*] Tienes :count artículos"
  }
}
```

The filename becomes the group prefix. Its objects are flattened recursively:

| Resulting key | Stored line |
| --- | --- |
| `shop.welcome` | `Bienvenido, :name` |
| `shop.account.title` | `Tu cuenta` |
| `shop.account.updated` | `Los datos se guardaron correctamente` |
| `shop.cart.items` | The complete string with segments separated by `\|`. |

Groups are only searched as `resources/lang/<locale>/*.json`. Objects inside the JSON support nesting; additional subdirectories are not traversed. To organize a domain, create a group file and use nested objects inside it.

The corresponding `resources/lang/en/shop.json` file can contain:

```json
{
  "welcome": "Welcome, :name",
  "account": {
    "title": "Your account",
    "updated": "Your details were saved successfully"
  },
  "cart": {
    "items": "{0} Your cart is empty|{1} You have one item|[2,*] You have :count items"
  },
  "help": "Contact support"
}
```

See [translating content](/en/localization/translating-content) for interpolation, key existence checks, and plural selection.

### Precedence when keys overlap

For each locale, the loader follows this sequence:

1. Read grouped files in filename order and flatten their objects.
2. Read `<locale>.json` and merge its entries last.
3. Keep the last written value when two entries produce the same key.

For example, `es/shop.json` can define `shop.account.title`, while `es.json` contains:

```json
{
  "shop.account.title": "Mi cuenta"
}
```

In this case, `Lang.get("shop.account.title", locale="es")` returns `Mi cuenta`. The root file also flattens nested objects starting from their own key, without adding a group name. Avoid defining the same key in multiple ways unless you specifically intend this replacement.

## JSON types and errors

Each file must have a JSON object at its root. Nested objects become dotted keys, and leaf values should be translation text. The loader accepts other leaves but converts them with Python's `str()`: a boolean `true` becomes `"True"`, `null` becomes `"None"`, and a list becomes its Python representation. They are not retained as typed JSON values or lists of translations. Use strings for stable, explicit results.

A missing file or locale directory does not prevent resolving other locales. If a discovered file disappears before it is read, `TranslationFileNotFoundException` is raised. Invalid JSON, incompatible encoding, or a root value that is not an object produces `TranslationSyntaxException`. Filesystem read errors may propagate; fallback applies to **missing keys**, rather than errors loading a damaged source.

Empty objects generate no lines. Keys already containing dots share the same notation as nested objects and can collide with them. Keep a consistent convention within each group.

## Choose and discover locale codes

Use codes such as `en`, `es`, `es-CO`, `pt_BR`, or `zh-Hant`. The translator accepts groups of ASCII letters and digits separated by a single `-` or `_`; it rejects empty codes, whitespace, slashes, and segments such as `../es`. It does not check a language registry or convert the code to a canonical form.

`es-CO`, `es_CO`, and `es-co` are different locale keys for the translator. Create files and query codes with matching spelling. On case-insensitive filesystems, disk access may be less strict, but the framework does not normalize names.

`APP_LOCALE` also initializes `DateTime`'s date locale during startup. Choose a value supported by Pendulum for that shared setting. A code valid for catalogs does not guarantee date-formatting support. When those codes differ, retain a supported shared default and select the catalog through `locale=` on each call. See [application and views](/en/localization/application-and-views) for per-user date formatting.

`Lang.availableLocales()` returns a sorted tuple of valid locale codes discovered in root `.json` files and directories containing at least one `.json` file directly. Discovery skips malformed locale names and sources resolving outside the language root; it does not parse file contents. An empty or malformed file can make a locale appear in discovery and fail on load. Check required keys to establish catalog completeness; this is neither a list of locales installed in Python nor a list of maps already loaded into the cache.

```python
from orionis.localization.contracts.translator import ITranslator


def language_picker(translator: ITranslator):
    return sorted(translator.availableLocales())
```

## How fallback works

With `locale="es-CO"` and `fallback_locale="en"`, a query searches for the key in `es-CO` and then in `en`. **It does not automatically search `es`**. Orionis uses the single configured fallback, without a regional hierarchy or an additional locale list.

With the preceding examples and `APP_FALLBACK_LOCALE=en`, `Lang.get("shop.help", locale="es")` returns `Contact support`, because the key exists only in English. If it is also absent from English, the missing-key handler is consulted if registered; otherwise, the key itself is returned. `Lang.has(..., fallback=False)` checks whether the translation exists specifically in the requested locale.

Selecting `locale=` for a query does not change the shared active locale. Use this argument for requests from different users, as described in [application and views](/en/localization/application-and-views).

<a id="locale-cache-limits"></a>

## Locale cache limits and missing files

`TranslationRepository(loader, *, max_locales=256, negative_ttl=30)` retains at most **256 locale maps per repository**, counting both populated and empty maps. `get()` refreshes recency; reaching capacity evicts the least recently used map. `has()` checks the cache without loading files or changing that order. An empty result is retried after **30 seconds** by default, including both missing locales and valid files such as `{}` that produce no keys.

`max_locales` must be a positive integer excluding booleans. `negative_ttl` must be finite and nonnegative; zero retries empty results on the next read. These are repository constructor options, not `APP_*` environment settings. The native `LocalizationManager` constructs its loader and repository directly: registering a separate `ITranslationRepository` binding does not configure that manager. Construct a translator explicitly for a custom budget.

Populated maps do not watch the filesystem and remain cached until eviction or explicit invalidation. `Lang.reload("es")` discards one locale; `Lang.reload()` or `Lang.flush()` discards all entries. The next lookup reads the files: reloading does not validate JSON in advance or change the active locale. In a multi-worker deployment, invalidate or restart every process that may retain earlier data. Loading stays synchronous; preload required locales at startup when first-request file I/O is undesirable. Cached maps are shared within the repository, so consumers should not mutate them.

<a id="public-catalog"></a>

## Share selected groups with the frontend

Use `Lang.catalog(groups, locale=None, *, refresh=False, max_bytes=None)` in an application with active providers. Choose only group files whose **entire contents** can be public. Provide a tuple of unique group names without paths or extensions. For example, with `en` as the fallback locale, prepare these entries under the application's language path.

| File | Contents |
| --- | --- |
| `en/ui.json` | `{"title": "Hello", "save": "Save"}` |
| `es/ui.json` | `{"title": "Hola"}` |

```python
from orionis.support.facades import Lang

catalog = Lang.catalog(("ui",), locale="es", max_bytes=16_384)
title = catalog["messages"]["ui.title"]
save = catalog["messages"]["ui.save"]
```

The returned dictionary has `locale="es"`, the sorted list `locales` of languages with selected groups and a fresh, flat `messages` map. Here `title` is `"Hola"` and `save` is `"Save"`. The requested language overrides the fallback one key at a time. Root locale overrides such as `es.json` and unrelated groups stay out of the catalog. Passing `locale` leaves the shared locale unchanged. Without it, the translator uses its active locale. Mutating a returned catalog leaves later calls unaffected.

The repository caches one group selection and byte budget separately from its merged server translations. Changing either replaces that group cache. In development, `refresh=True` rechecks the source files and invalidates changed languages. `max_bytes` counts the UTF-8 bytes of flattened keys and message text **per language**, before merging. Exceeding it raises `TranslationSyntaxException`. This budget measures translation content, so the serialized page can be larger.

A custom `ITranslator` must implement public group isolation to support `catalog()`. The default contract raises `NotImplementedError`. The built-in translator requires its group-aware repository and loader. Configure [Inertia translations](/en/inertia/configuration) only after confirming that the chosen translator supports these groups.

## Loader and repository integration

`TranslationLoader(path: Path)` implements `ITranslationLoader`. Its synchronous `load(locale)` returns a flattened translation map, and `availableLocales()` returns sorted discovered locale codes. Loading a missing locale returns an empty map. Invalid codes raise `InvalidLocaleException`; malformed JSON raises `TranslationSyntaxException`; a file disappearing during loading raises `TranslationFileNotFoundException`. A resolved source outside the language root raises `TranslationException`, including symbolic links that escape that root.

`validate_locale(locale: str) -> str`, from `orionis.localization.validators`, accepts segments of ASCII letters and digits separated by single `-` or `_` characters and preserves their case. It raises `InvalidLocaleException` for invalid types, whitespace, paths, or empty segments; syntactic validity does not prove a locale exists. These exceptions derive from `TranslationException`.

For a specialized service within your application, provide the language path explicitly. It need not exist yet; constructing the loader does not create the directory:

```python
from pathlib import Path
from orionis.localization import TranslationLoader, TranslationRepository, Translator


def build_translator(language_directory: Path) -> Translator:
    """
    Build a translator with an independent bounded catalog cache.

    Parameters
    ----------
    language_directory : Path
        Directory containing root and grouped translation files.

    Returns
    -------
    Translator
        Translator whose catalogs load on the first lookup.
    """
    loader = TranslationLoader(language_directory)
    repository = TranslationRepository(loader, max_locales=32, negative_ttl=10)
    return Translator(
        locale="en",
        fallback="en",
        loader=loader,
        repository=repository,
    )
```


The returned translator uses the same `get()`, `has()`, `choice()`, and invalidation APIs as `Lang`. Construction does not load the files or replace the application's shared translator. `LocalizationProvider` registers `ILocalizationManager` as a singleton. During boot, it obtains that manager's translator, binds it as `ITranslator`, and pins `Lang`. This example creates an independent instance without modifying those application registrations.

`TranslationRepository` implements `ITranslationRepository`; all its methods are synchronous:

| Method | Result |
| --- | --- |
| `get(locale: str) -> TranslationMap` | Load or return the shared cached map; refresh its LRU position. |
| `has(locale: str) -> bool` | Check the cached locale without loading; remove an expired empty entry. |
| `forget(locale: str) -> bool` | Remove a cached entry and its expiry, returning whether it existed. |
| `flush() -> None` | Clear every cached map and expiry. |
| `loadedLocales() -> tuple[str, ...]` | Report cached locale codes from least to most recently used, excluding expired empty entries; it does not scan the filesystem. |

The repository serializes access with an `RLock`, including synchronous loader reads. Cold loads for different locales in the same repository also serialize. The manager publishes one translator across concurrent first resolutions. The translator's active locale is still shared state: use per-call `locale=` for concurrent requests.

Pass the application language directory. This repository is private to the example.

```python
from pathlib import Path
from orionis.localization import TranslationLoader, TranslationRepository, Translator


def inspect_messages(path: Path):
    loader = TranslationLoader(path)
    repository = TranslationRepository(loader)
    translator = Translator(locale="en", fallback="en", loader=loader, repository=repository)
    raw = loader.load("en")
    label = translator.choice("orders.count", 2)
    loaded = repository.loadedLocales()
    repository.forget("en")
    repository.flush()
    return len(raw), label, loaded
```

### Verify a catalog update

Save this native test as `tests/localization/test_catalog_reload.py`. It uses temporary JSON fixtures inside the application's test runner, preserves your real catalogs and checks that `reload()` invalidates without reading immediately:

```python
# ruff: noqa: PT009
# Keep the framework's native TestCase assertions and exception checks.
"""Verify catalog reload using temporary JSON resources in the native runner."""

from pathlib import Path
from tempfile import TemporaryDirectory

from orionis.localization import TranslationLoader, TranslationRepository, Translator
from orionis.test import TestCase


class TestCatalogReload(TestCase):
    """Check catalog precedence without changing application translations."""

    def testFilePrecedenceAndReload(self) -> None:
        """Invalidate one catalog and observe its updated resource on lookup.

        Returns
        -------
        None
            Assert root precedence, fallback and reload on owned JSON fixtures.
        """
        with TemporaryDirectory(prefix="orionis-catalog-test-") as directory:
            root = Path(directory)
            (root / "en").mkdir()
            (root / "en/shop.json").write_text(
                '{"title": "Grouped title", "help": "Contact support"}',
                encoding="utf-8",
            )
            (root / "en.json").write_text('{"shop.title": "Shop"}', encoding="utf-8")
            spanish = root / "es.json"
            spanish.write_text('{"shop.title": "Tienda"}', encoding="utf-8")
            loader = TranslationLoader(root)
            repository = TranslationRepository(loader, max_locales=32, negative_ttl=10)
            translator = Translator(
                locale="es", fallback="en", loader=loader, repository=repository,
            )
            self.assertEqual(translator.get("shop.title", locale="en"), "Shop")
            self.assertEqual(translator.get("shop.help"), "Contact support")
            self.assertEqual(translator.get("shop.title"), "Tienda")
            spanish.write_text('{"shop.title": "Mi tienda"}', encoding="utf-8")
            self.assertEqual(translator.get("shop.title"), "Tienda")
            translator.reload("es")
            self.assertFalse(repository.has("es"))
            self.assertEqual(translator.get("shop.title"), "Mi tienda")
            self.assertEqual(translator.getLocale(), "es")
```

```shell
uv run orionis tests --start-dir tests/localization --file-pattern test_catalog_reload.py --no-panel
```
