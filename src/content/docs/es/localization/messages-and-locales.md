---
title: "Archivos, idiomas y configuración"
description: "Organiza archivos JSON, configura idiomas y comprende la resolución de claves y el fallback de Orionis."
editUrl: true
lastUpdated: false
---

Orionis lee traducciones desde archivos JSON UTF-8 y reúne las líneas de cada idioma en un mapa de claves. Puedes combinar claves de texto literal con archivos agrupados por responsabilidad. El directorio predeterminado es `resources/lang/`, relativo a la raíz de la aplicación.

## Configurar los idiomas de la aplicación

Los ajustes pertenecen a `config/app.py`, no a la configuración de vistas. Estos son los tres campos de la clase `BootstrapApp` relacionados con traducciones; conserva los demás campos de tu archivo:

```python
from dataclasses import dataclass, field

from orionis.environment import Env
from orionis.foundation.config.app import App


@dataclass(frozen=True, kw_only=True)
class BootstrapApp(App):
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

Por ejemplo, en `.env`:

```dotenv
APP_LOCALE=es
APP_FALLBACK_LOCALE=en
APP_LANGUAGE_PATH=resources/lang/
```

`language_path` admite una ruta absoluta o una ruta relativa a `app.basePath`. La configuración valida que estos campos sean cadenas no vacías; el traductor valida también la sintaxis del código de idioma durante su construcción. No es necesario que cada código tenga archivos: un idioma sin fuentes produce un mapa vacío y permite continuar con el fallback.

Si configuras la aplicación explícitamente desde `bootstrap/app.py`, incorpora los campos a su llamada existente a `withConfigApp(...)`, antes de `app.create()`:

```python
app.withConfigApp(
    locale="es",
    fallback_locale="en",
    language_path="resources/lang/",
)
```

Conserva en esa misma llamada las demás opciones que ya utilice tu aplicación. El manager construye el traductor con estos valores al arrancar; modificar la configuración después no reconstruye el traductor ya resuelto.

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

Utiliza códigos como `en`, `es`, `es-CO`, `pt_BR` o `zh-Hant`. El traductor admite grupos alfanuméricos separados por `-` o `_`; rechaza códigos vacíos, espacios habituales, barras y segmentos como `../es`. No verifica un registro de idiomas ni transforma el código a una forma canónica.

`es-CO`, `es_CO` y `es-co` son claves de idioma diferentes para el traductor. Crea archivos y consulta códigos con la misma escritura. En sistemas de archivos que no distinguen mayúsculas, el acceso al disco puede resultar menos estricto, pero el framework no normaliza los nombres.

`Lang.availableLocales()` devuelve una tupla ordenada de códigos válidos descubiertos en archivos `.json` de la raíz y directorios con al menos un `.json` directo. Omite nombres de idioma mal formados y fuentes resueltas fuera de la raíz; no analiza el contenido JSON. No representa los idiomas instalados en Python ni los mapas ya cargados en caché.

## Cómo se aplica el fallback

Con `locale="es-CO"` y `fallback_locale="en"`, una consulta busca la clave en `es-CO` y después en `en`. **No busca automáticamente en `es`**. Orionis utiliza el único fallback configurado, sin jerarquía regional ni lista adicional de idiomas.

Con los ejemplos anteriores y `APP_FALLBACK_LOCALE=en`, `Lang.get("shop.help", locale="es")` devuelve `Contact support`, porque la clave existe únicamente en inglés. Si tampoco existe en inglés, se consulta el handler de claves ausentes, si lo registraste; en caso contrario, se devuelve la propia clave. `Lang.has(..., fallback=False)` permite comprobar si la traducción está presente específicamente en el idioma solicitado.

Seleccionar `locale=` en una consulta no cambia el idioma activo compartido. Utiliza este argumento para peticiones de usuarios distintos, como se explica en [aplicación y vistas](/es/localization/application-and-views).

<a id="locale-cache-limits"></a>

## Límites de caché de idiomas y archivos ausentes

`TranslationRepository(loader, *, max_locales=256, negative_ttl=30)` conserva hasta **256 mapas de idiomas por repositorio**, contando mapas poblados y vacíos. Las lecturas actualizan su uso reciente; al alcanzar la capacidad se expulsa el menos utilizado recientemente. Los resultados vacíos se vuelven a consultar después de **30 segundos** de forma predeterminada, evitando retener indefinidamente un idioma ausente que luego se añade.

`max_locales` debe ser un entero positivo sin booleanos. `negative_ttl` debe ser finito y no negativo; cero reintenta los resultados vacíos en la siguiente lectura. Son opciones del constructor del repositorio, no variables `APP_*`. `LocalizationManager` construye directamente su loader y su repositorio: registrar por separado un binding de `ITranslationRepository` no configura ese manager. Construye un traductor explícito si necesitas otro presupuesto.

Tras editar los archivos de traducción, llama a `Lang.reload("es")` para descartar el mapa en español o a `Lang.reload()` para descartar todos los idiomas cacheados por ese traductor. La firma es `reload(locale: str | None = None) -> None`. La siguiente consulta de un idioma invalidado lee sus archivos. Utiliza `Lang.forget(locale)` si necesitas un booleano que indique si se eliminó una entrada. Un código de idioma inválido lanza `InvalidLocaleException`.

Estas llamadas son síncronas una vez iniciado el proveedor de localización. Carga los idiomas necesarios durante el arranque si quieres evitar la lectura de archivos en su primera petición. Las lecturas del repositorio comparten el mapa cacheado, así que trátalo como de solo lectura.

## Integrar el loader y el repositorio

`TranslationLoader(path: Path)` implementa `ITranslationLoader`. Su `load(locale)` síncrono devuelve un mapa aplanado de traducciones y `availableLocales()` devuelve códigos descubiertos ordenados. Cargar un idioma ausente devuelve un mapa vacío. Un código inválido genera `InvalidLocaleException`; JSON incorrecto genera `TranslationSyntaxException`; un archivo que desaparece durante la carga genera `TranslationFileNotFoundException`. Una fuente resuelta fuera de la raíz de idiomas genera `TranslationException`, incluidos enlaces simbólicos que escapan de ella.

`validate_locale(locale: str) -> str`, de `orionis.localization.validators`, acepta segmentos alfanuméricos separados por un único `-` o `_` y conserva sus mayúsculas. Genera `InvalidLocaleException` ante tipos inválidos, espacios, rutas o segmentos vacíos; la validez sintáctica no prueba que el idioma exista. Estas excepciones derivan de `TranslationException`.

Para anotar extensiones, importa `TranslationMap`, `LocaleCache` y `MissingKeyHandler` de `orionis.localization.types`. `TranslationMap` representa el `dict[str, str]` plano de un idioma. `LocaleCache` asocia cada idioma con su mapa. Un `MissingKeyHandler` recibe la clave ausente y el idioma, y devuelve un texto de reemplazo o `None`.

Para un traductor independiente o un servicio propio, proporciona explícitamente el directorio de idiomas existente:

```python
from pathlib import Path
from orionis.localization import TranslationLoader, TranslationRepository, Translator


def build_translator(language_directory: Path) -> Translator:
    loader = TranslationLoader(language_directory)
    repository = TranslationRepository(loader, max_locales=32, negative_ttl=10)
    return Translator(
        locale="en",
        fallback="en",
        loader=loader,
        repository=repository,
    )
```


El traductor devuelto expone las mismas APIs `get()`, `has()`, `choice()` e invalidación que `Lang`. Construirlo no carga los archivos ni reemplaza el traductor compartido. `LocalizationProvider` registra `ILocalizationManager` como singleton, después enlaza el resultado de `LocalizationManager.translator()` como `ITranslator` y fija `Lang` durante boot. Una implementación global propia debe registrarse antes de ese paso de boot.

`TranslationRepository` implementa `ITranslationRepository`; todos sus métodos son síncronos:

| Método | Resultado |
| --- | --- |
| `get(locale: str) -> TranslationMap` | Carga o devuelve el mapa cacheado compartido y actualiza su posición LRU. |
| `has(locale: str) -> bool` | Comprueba el idioma cacheado sin cargarlo; elimina una entrada vacía expirada. |
| `forget(locale: str) -> bool` | Elimina la entrada y su expiración, indicando si existía. |
| `flush() -> None` | Limpia todos los mapas y expiraciones. |
| `loadedLocales() -> tuple[str, ...]` | Informa los códigos cacheados, excluyendo entradas vacías expiradas; no recorre el disco. |

El repositorio serializa el acceso con un `RLock`; el manager publica un único traductor ante primeras resoluciones concurrentes. El idioma activo del traductor aún es estado compartido: utiliza `locale=` por llamada en peticiones concurrentes.
