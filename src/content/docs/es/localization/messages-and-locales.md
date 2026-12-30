---
title: "Archivos, idiomas y configuración"
description: "Organiza archivos JSON, configura idiomas y comprende la resolución de claves y el fallback de Orionis."
editUrl: true
lastUpdated: false
---

Orionis lee traducciones desde archivos JSON UTF-8 y reúne las líneas de cada idioma en un mapa de claves. Puedes combinar claves de texto literal con archivos agrupados por responsabilidad. El directorio predeterminado es `resources/lang/`, relativo a la raíz de la aplicación.

Trabaja con los catálogos de tu aplicación existente y conserva sus entradas. Cada archivo JSON descubierto debe contener un objeto válido, incluidos los archivos raíz como `en.json` o `es.json`. Un catálogo vacío es `{}`; un archivo de cero bytes no es JSON válido y produce `TranslationSyntaxException` al cargar ese idioma.

## Configurar los idiomas de la aplicación

Consulta los valores efectivos de `app.locale`, `app.fallback_locale` y `app.language_path` antes de añadir mensajes. No hace falta regenerar configuración. La clase siguiente es una referencia de esos campos; edita solo un ajuste que quieras cambiar en la fuente existente, conservando las demás opciones. `bootstrap:config app` es una ayuda opcional solo si realmente falta un archivo editable.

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

| Campo | Variable de entorno | Valor predeterminado | Función |
| --- | --- | --- | --- |
| `locale` | `APP_LOCALE` | `"en"` | Idioma activo inicial del traductor compartido. |
| `fallback_locale` | `APP_FALLBACK_LOCALE` | `"en"` | Segundo idioma consultado cuando falta una clave. |
| `language_path` | `APP_LANGUAGE_PATH` | `"resources/lang/"` | Directorio que contiene todos los idiomas. |

Los valores siguientes ilustran el formato de los campos, no ajustes que debas copiar sobre el idioma o ruta de catálogos de la aplicación activa:

```dotenv
APP_LOCALE=es
APP_FALLBACK_LOCALE=en
APP_LANGUAGE_PATH=resources/lang/
```

`language_path` admite una ruta absoluta o una ruta relativa a `app.basePath`. La configuración valida que estos campos sean cadenas no vacías; el traductor valida también la sintaxis del código de idioma durante su construcción. No es necesario que cada código tenga archivos: un idioma sin fuentes produce un mapa vacío y permite continuar con el fallback.

Si no utilizas una dataclass de configuración de aplicación que defina esos campos, puedes establecerlos desde la llamada existente a `withConfigApp(...)` en `bootstrap/app.py`, antes de `app.create()`:

```python
app.withConfigApp(
    locale="es",
    fallback_locale="en",
    language_path="resources/lang/",
)
```

Conserva en esa misma llamada las demás opciones que ya utilice tu aplicación. Los valores programáticos se combinan antes que las dataclasses descubiertas: una clase en `config/app.py`, incluidos sus campos heredados, puede sustituirlos. Si tu proyecto utiliza ese archivo, configura sus campos o variables de entorno en lugar de asumir que `withConfigApp(...)` tiene prioridad. El manager construye el traductor con la configuración efectiva al arrancar; modificarla después no reconstruye el traductor ya resuelto.

Integra los ajustes en el arranque existente. Conserva una única creación de la aplicación.

```python
from orionis.foundation.contracts.application import IApplication


def configure(app: IApplication):
    app.withConfigApp(locale="es", fallback_locale="en", language_path="resources/lang/")
    return app.create()
```

## Crear los archivos de traducción

Una organización posible es:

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

Los archivos se crean directamente en el proyecto. No son módulos Python ni necesitan archivos de inicialización. El loader busca archivos con extensión `.json`; no interpreta YAML, archivos Python ni plantillas Jinja como fuentes de traducciones.

### Claves de texto literal

Utiliza `resources/lang/es.json` cuando prefieras traducir el propio texto fuente:

```json
{
  "Save changes": "Guardar cambios",
  "Welcome, :name": "Bienvenido, :name"
}
```

La clave se consulta completa, incluidos espacios, puntuación y mayúsculas. Por ejemplo, `Lang.get("Save changes", locale="es")` devuelve `Guardar cambios` y `Lang.get("Welcome, :name", locale="es", name="Ada")` devuelve `Bienvenido, Ada`.

### Archivos agrupados y objetos anidados

Utiliza `resources/lang/es/shop.json` para agrupar mensajes relacionados:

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

El nombre del archivo se convierte en el prefijo del grupo. Sus objetos se aplanan recursivamente:

| Clave resultante | Línea almacenada |
| --- | --- |
| `shop.welcome` | `Bienvenido, :name` |
| `shop.account.title` | `Tu cuenta` |
| `shop.account.updated` | `Los datos se guardaron correctamente` |
| `shop.cart.items` | La cadena completa con sus segmentos separados por `\|`. |

Los grupos se buscan únicamente como `resources/lang/<idioma>/*.json`. Los objetos dentro del JSON sí admiten anidamiento; los subdirectorios adicionales no se recorren. Para organizar un dominio, crea un archivo de grupo y utiliza objetos anidados dentro de él.

El archivo equivalente `resources/lang/en/shop.json` puede contener:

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

Consulta [traducir contenido](/es/localization/translating-content) para interpolación, comprobación de claves y selección de plurales.

### Precedencia cuando coinciden claves

Para cada idioma, el loader realiza este recorrido:

1. Lee los archivos agrupados en orden de nombre de archivo y aplana sus objetos.
2. Lee `<idioma>.json` y combina sus entradas al final.
3. Conserva el último valor escrito cuando dos entradas generan la misma clave.

Por ejemplo, `es/shop.json` puede definir `shop.account.title`, mientras `es.json` contiene:

```json
{
  "shop.account.title": "Mi cuenta"
}
```

En ese caso, `Lang.get("shop.account.title", locale="es")` devuelve `Mi cuenta`. El archivo raíz también aplana objetos anidados desde su propia clave, sin añadir un nombre de grupo. Evita definir una misma clave de varias maneras salvo que busques expresamente esta sustitución.

## Tipos y errores del JSON

La raíz de cada archivo debe ser un objeto JSON. Los objetos anidados se convierten en claves con puntos y las hojas deben ser textos de traducción. El loader acepta otras hojas, pero las convierte con `str()` de Python: un booleano `true` termina como `"True"`, `null` como `"None"` y una lista como su representación de Python. No se conservan como valores JSON tipados ni como listas de traducciones. Utiliza cadenas para obtener un resultado estable y explícito.

Un archivo inexistente o un directorio de idioma ausente no impide resolver otros idiomas. Si un archivo descubierto desaparece antes de leerlo, se lanza `TranslationFileNotFoundException`. JSON inválido, codificación incompatible o una raíz que no sea un objeto producen `TranslationSyntaxException`. Los errores de lectura del sistema de archivos pueden propagarse; el fallback se aplica a **claves ausentes**, no a errores al cargar una fuente dañada.

Los objetos vacíos no generan líneas. Las claves que ya contienen puntos se combinan con la misma notación que los objetos anidados, de modo que pueden colisionar con ellos. Mantén una convención uniforme dentro de cada grupo.

## Elegir y descubrir códigos de idioma

Utiliza códigos como `en`, `es`, `es-CO`, `pt_BR` o `zh-Hant`. El traductor admite grupos de letras ASCII y dígitos separados por un único `-` o `_`; rechaza códigos vacíos, espacios, barras y segmentos como `../es`. No verifica un registro de idiomas ni transforma el código a una forma canónica.

`es-CO`, `es_CO` y `es-co` son claves de idioma diferentes para el traductor. Crea archivos y consulta códigos con la misma escritura. En sistemas de archivos que no distinguen mayúsculas, el acceso al disco puede resultar menos estricto, pero el framework no normaliza los nombres.

`APP_LOCALE` también inicializa el idioma de fechas de `DateTime` durante el arranque; elige un valor admitido por Pendulum para ese ajuste global. La validez de un código para catálogos no garantiza soporte para fechas. Si ambos códigos difieren, conserva un valor global compatible y selecciona el catálogo mediante `locale=` en cada llamada. Consulta [aplicación y vistas](/es/localization/application-and-views) para formatear fechas por usuario.

`Lang.availableLocales()` devuelve una tupla ordenada de códigos válidos descubiertos en archivos `.json` de la raíz y directorios con al menos un archivo `.json` directo. Omite nombres de idioma mal formados y fuentes resueltas fuera de la raíz; no analiza el contenido JSON. Un archivo vacío o incorrecto puede hacer que un idioma aparezca en el descubrimiento y falle al cargarlo. Comprueba las claves obligatorias para saber si un catálogo está completo; el listado no representa los idiomas instalados en Python ni los mapas ya cargados en caché.

```python
from orionis.localization.contracts.translator import ITranslator


def language_picker(translator: ITranslator):
    return sorted(translator.availableLocales())
```

## Cómo se aplica el fallback

Con `locale="es-CO"` y `fallback_locale="en"`, una consulta busca la clave en `es-CO` y después en `en`. **No busca automáticamente en `es`**. Orionis utiliza el único fallback configurado, sin jerarquía regional ni lista adicional de idiomas.

Con los ejemplos anteriores y `APP_FALLBACK_LOCALE=en`, `Lang.get("shop.help", locale="es")` devuelve `Contact support`, porque la clave existe únicamente en inglés. Si tampoco existe en inglés, se consulta el handler de claves ausentes, si lo registraste; en caso contrario, se devuelve la propia clave. `Lang.has(..., fallback=False)` permite comprobar si la traducción está presente específicamente en el idioma solicitado.

Seleccionar `locale=` en una consulta no cambia el idioma activo compartido. Utiliza este argumento para peticiones de usuarios distintos, como se explica en [aplicación y vistas](/es/localization/application-and-views).

<a id="locale-cache-limits"></a>

## Límites de caché de idiomas y archivos ausentes

`TranslationRepository(loader, *, max_locales=256, negative_ttl=30)` conserva hasta **256 mapas de idiomas por repositorio**, contando mapas poblados y vacíos. `get()` actualiza su uso reciente; al alcanzar la capacidad se expulsa el menos utilizado recientemente. `has()` consulta la caché sin cargar archivos ni cambiar ese orden. Los resultados vacíos se vuelven a consultar después de **30 segundos** de forma predeterminada: esto incluye idiomas ausentes y archivos válidos como `{}` que no generan ninguna clave.

`max_locales` debe ser un entero positivo sin booleanos. `negative_ttl` debe ser finito y no negativo; cero reintenta los resultados vacíos en la siguiente lectura. Son opciones del constructor del repositorio, no variables `APP_*`. `LocalizationManager` construye directamente su loader y su repositorio: registrar por separado un binding de `ITranslationRepository` no configura ese manager. Construye un traductor explícito si necesitas otro presupuesto.

Los mapas poblados no vigilan el filesystem y permanecen cacheados hasta su expulsión o invalidación. `Lang.reload("es")` descarta un idioma; `Lang.reload()` o `Lang.flush()` descartan todos. La siguiente consulta realiza la lectura: recargar no valida anticipadamente el JSON ni cambia el idioma activo. Si despliegas varios workers, invalida o reinicia cada proceso que pueda conservar datos anteriores. La carga es síncrona; precarga los idiomas necesarios al iniciar si quieres evitar I/O en la primera petición. Los mapas se comparten dentro del repositorio: no los mutes.

<a id="public-catalog"></a>

## Compartir grupos seleccionados con el frontend

Usa `Lang.catalog(groups, locale=None, *, refresh=False, max_bytes=None)` en una aplicación con los proveedores activos. Elige únicamente archivos de grupo cuyo **contenido completo** puedas hacer público. Proporciona una tupla de nombres únicos sin rutas ni extensiones. Por ejemplo, con `en` como idioma de respaldo, prepara estas entradas bajo la ruta de idiomas de la aplicación.

| Archivo | Contenido |
| --- | --- |
| `en/ui.json` | `{"title": "Hello", "save": "Save"}` |
| `es/ui.json` | `{"title": "Hola"}` |

```python
from orionis.support.facades import Lang

catalog = Lang.catalog(("ui",), locale="es", max_bytes=16_384)
title = catalog["messages"]["ui.title"]
save = catalog["messages"]["ui.save"]
```

El diccionario devuelto contiene `locale="es"`, la lista ordenada `locales` de idiomas con grupos seleccionados y un mapa plano nuevo, `messages`. Aquí `title` vale `"Hola"` y `save` vale `"Save"`. El idioma solicitado prevalece sobre el de respaldo clave por clave. Las sobrescrituras del archivo raíz como `es.json` y los demás grupos quedan fuera del catálogo. Pasar `locale` conserva el idioma compartido. Si se omite, el traductor utiliza su idioma activo. Modificar el catálogo recibido no afecta a las llamadas posteriores.

El repositorio mantiene en caché una selección de grupos y un límite de bytes por separado de las traducciones combinadas del servidor. Cambiar cualquiera de los dos reemplaza esa caché de grupos. En desarrollo, `refresh=True` revisa los archivos e invalida los idiomas modificados. `max_bytes` cuenta los bytes UTF-8 de las claves aplanadas y los mensajes **por idioma**, antes de combinarlos. Si se supera el límite, se lanza `TranslationSyntaxException`. El límite mide el contenido traducido, por lo que la página serializada puede ser mayor.

Un `ITranslator` personalizado debe implementar el aislamiento de grupos públicos para admitir `catalog()`. El contrato base lanza `NotImplementedError`. El traductor nativo requiere su repositorio y su cargador compatibles con grupos. Activa las [traducciones de Inertia](/es/inertia/configuration) después de confirmar que el traductor elegido admite esos grupos.

## Integrar el loader y el repositorio

`TranslationLoader(path: Path)` implementa `ITranslationLoader`. Su `load(locale)` síncrono devuelve un mapa aplanado de traducciones y `availableLocales()` devuelve códigos descubiertos ordenados. Cargar un idioma ausente devuelve un mapa vacío. Un código inválido genera `InvalidLocaleException`; JSON incorrecto genera `TranslationSyntaxException`; un archivo que desaparece durante la carga genera `TranslationFileNotFoundException`. Una fuente resuelta fuera de la raíz de idiomas genera `TranslationException`, incluidos enlaces simbólicos que escapan de ella.

`validate_locale(locale: str) -> str`, de `orionis.localization.validators`, acepta segmentos de letras ASCII y dígitos separados por un único `-` o `_` y conserva sus mayúsculas. Genera `InvalidLocaleException` ante tipos inválidos, espacios, rutas o segmentos vacíos; la validez sintáctica no prueba que el idioma exista. Estas excepciones derivan de `TranslationException`.

Para un servicio especializado dentro de tu aplicación, proporciona explícitamente la ruta de los idiomas. Puede no existir todavía; construir el loader no crea el directorio:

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


El traductor devuelto expone las mismas APIs `get()`, `has()`, `choice()` e invalidación que `Lang`. Construirlo no carga los archivos ni reemplaza el traductor compartido. `LocalizationProvider` registra `ILocalizationManager` como singleton; durante boot obtiene su traductor, lo enlaza como `ITranslator` y fija `Lang`. Este ejemplo crea una instancia independiente y no modifica esos registros de la aplicación.

`TranslationRepository` implementa `ITranslationRepository`; todos sus métodos son síncronos:

| Método | Resultado |
| --- | --- |
| `get(locale: str) -> TranslationMap` | Carga o devuelve el mapa cacheado compartido y actualiza su posición LRU. |
| `has(locale: str) -> bool` | Comprueba el idioma cacheado sin cargarlo; elimina una entrada vacía expirada. |
| `forget(locale: str) -> bool` | Elimina la entrada y su expiración, indicando si existía. |
| `flush() -> None` | Limpia todos los mapas y expiraciones. |
| `loadedLocales() -> tuple[str, ...]` | Informa los códigos cacheados de menos a más recientemente utilizados, excluyendo entradas vacías expiradas; no recorre el disco. |

El repositorio serializa el acceso con un `RLock`, incluida la lectura síncrona del loader: las cargas frías de idiomas distintos en el mismo repositorio también se serializan. El manager publica un único traductor ante primeras resoluciones concurrentes. El idioma activo del traductor aún es estado compartido: utiliza `locale=` por llamada en peticiones concurrentes.

Pasa el directorio de idiomas de la aplicación. Este repositorio es exclusivo del ejemplo.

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

### Comprobar la actualización de un catálogo

Guarda esta prueba nativa como `tests/localization/test_catalog_reload.py`. Utiliza fixtures JSON temporales dentro del runner de la aplicación, conserva tus catálogos reales y comprueba que `reload()` invalida sin leer inmediatamente:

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
