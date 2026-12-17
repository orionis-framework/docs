---
title: "Faker: proveedores I–L"
description: "Firmas, parámetros, locales y ejemplos de los proveedores I-L."
editUrl: true
lastUpdated: false
---

Esta guía parte de **tu aplicación Orionis existente, configurada y en ejecución**. Trabaja desde su raíz y conserva su entorno, `APP_KEY`, configuración, modelos, bootstrap y rutas. Añade únicamente los componentes que falten; si un archivo o una ruta del ejemplo ya existe, integra el cambio sin sobrescribirlo. Los comandos siguientes utilizan el runtime nativo de esa misma aplicación.


Esta referencia cubre **100 nombres públicos** del tramo I-L. Para Orionis **1.16.0**, el catálogo completo contiene **675 métodos de proveedor tipados** (**694 declaraciones con overloads**), **7 helpers del backend expuestos dinámicamente** y **6 proveedores adicionales disponibles solo en runtime**. La disponibilidad y los valores predeterminados concretos se comprobaron con **Faker 40.69.0 y sus 111 locales**. El archivo de tipos de Orionis se derivó originalmente de Faker 40.43.0: por eso se muestran por separado el contrato tipado y la firma instalada, sin asumir que siempre coinciden.

En una factory existente, usa `self.fake`; en un servicio, usa un generador `Fake` propio como el [preview del proyecto actual](/es/faker#generar-datos-desde-un-servicio-y-controlador-actuales). Los ejemplos de cada entrada usan `SampleFactory` solo como alias del fixture de comprobación. Conserva el locale explícito de la entrada y elige proveedores disponibles en tu backend instalado. No necesitas crear ese modelo, ejecutar migraciones ni instalar otra versión para usar Faker en tu aplicación.

## Índice del catálogo

[A-D](/es/faker/reference/a-d) · [E-H](/es/faker/reference/e-h) · [I-L](/es/faker/reference/i-l) · [M-P](/es/faker/reference/m-p) · [Q-T](/es/faker/reference/q-t) · [U-Z](/es/faker/reference/u-z)

<a id="faker-ianaid"></a>

## `ianaId`

`ianaId` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def ianaId() -> str
```

Firma real para `en_US`:

```text
fake.ianaId() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ianaId()
print(type(value).__name__, value)
```

<a id="faker-iban"></a>

## `iban`

`iban` genera identificadores bancarios ficticios; sus formatos no representan cuentas operativas.

Contrato tipado de Orionis:

```text
def iban() -> str
```

Firma real para `en_US`:

```text
fake.iban() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.iban()
print(type(value).__name__, value)
```

<a id="faker-ide"></a>

## `ide`

`ide` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def ide() -> str
```

Firma real para `fr_CH`:

```text
fake.ide() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `fr_CH`.

```python
fake = SampleFactory(locale="fr_CH", seed=7).fake
value = fake.ide()
print(type(value).__name__, value)
```

<a id="faker-identitycardnumber"></a>

## `identityCardNumber`

`identityCardNumber` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def identityCardNumber() -> str
```

Firma real para `pl_PL`:

```text
fake.identityCardNumber() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.identityCardNumber()
print(type(value).__name__, value)
```

<a id="faker-idi"></a>

## `idi`

`idi` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def idi() -> str
```

Firma real para `fr_CH`:

```text
fake.idi() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `fr_CH`.

```python
fake = SampleFactory(locale="fr_CH", seed=7).fake
value = fake.idi()
print(type(value).__name__, value)
```

<a id="faker-image"></a>

## `image`

Genera bytes de una imagen y requiere Pillow. Sin esa dependencia lanza faker.exceptions.UnsupportedFeature; algunos formatos también dependen de los codecs disponibles.

Contrato tipado de Orionis:

```text
def image(size: tuple[int, int]=..., image_format: str=..., hue: int | Sequence[int] | str | None=..., luminosity: str | None=...) -> bytes
```

Firma real para `en_US`:

```text
fake.image(size: Tuple[int, int] = (256, 256), image_format: str = 'png', hue: int | Sequence[int] | str | None = None, luminosity: str | None = None) -> bytes
```

| Parámetro | Propósito |
| --- | --- |
| `size` | Par (ancho, alto) de imagen en píxeles. |
| `image_format` | Formato de codificación de imagen, por ejemplo png. |
| `hue` | Matiz o familia de color admitida por el proveedor. |
| `luminosity` | Categoría de luminosidad del color. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

El ejemplo captura `UnsupportedFeature` e imprime `NoneType None` cuando Pillow no está instalado. Para generar bytes reales, instala la dependencia de imágenes en esta aplicación y ejecuta otra vez el script; un PNG imprime `bytes` y su número de bytes:

```shell
uv add Pillow
```

```python
from faker.exceptions import UnsupportedFeature

fake = SampleFactory(locale="en_US", seed=7).fake
try:
    value = fake.image(size=(32, 32), image_format="png")
except UnsupportedFeature:
    value = None
print(type(value).__name__, len(value) if value is not None else None)
```

<a id="faker-imageurl"></a>

## `imageUrl`

`imageUrl` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def imageUrl(width: int | None=..., height: int | None=..., placeholder_url: str | None=...) -> str
```

Firma real para `en_US`:

```text
fake.imageUrl(width: int | None = None, height: int | None = None, placeholder_url: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `width` | Ancho de la imagen de referencia en píxeles. |
| `height` | Altura de la imagen de referencia en píxeles. |
| `placeholder_url` | Plantilla de URL con marcadores {width} y {height}; solo genera la cadena, no descarga la imagen. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.imageUrl()
print(type(value).__name__, value)
```

<a id="faker-individualsinn"></a>

## `individualsInn`

`individualsInn` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def individualsInn() -> str
```

Firma real para `ru_RU`:

```text
fake.individualsInn() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.individualsInn()
print(type(value).__name__, value)
```

<a id="faker-individualsogrn"></a>

## `individualsOgrn`

`individualsOgrn` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def individualsOgrn() -> str
```

Firma real para `ru_RU`:

```text
fake.individualsOgrn() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.individualsOgrn()
print(type(value).__name__, value)
```

<a id="faker-initials"></a>

## `initials`

`initials` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def initials() -> str
```

Firma real para `ar_JO`:

```text
fake.initials() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ar_JO`.

```python
fake = SampleFactory(locale="ar_JO", seed=7).fake
value = fake.initials()
print(type(value).__name__, value)
```

<a id="faker-internetexplorer"></a>

## `internetExplorer`

`internetExplorer` genera cadenas y componentes User-Agent para simular clientes.

Contrato tipado de Orionis:

```text
def internetExplorer() -> str
```

Firma real para `en_US`:

```text
fake.internetExplorer() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.internetExplorer()
print(type(value).__name__, value)
```

<a id="faker-invalidssn"></a>

## `invalidSsn`

`invalidSsn` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def invalidSsn() -> str
```

Firma real para `en_US`:

```text
fake.invalidSsn() -> str
```

Disponibilidad verificada: 51 locales. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.invalidSsn()
print(type(value).__name__, value)
```

<a id="faker-iosplatformtoken"></a>

## `iosPlatformToken`

`iosPlatformToken` genera cadenas y componentes User-Agent para simular clientes.

Contrato tipado de Orionis:

```text
def iosPlatformToken() -> str
```

Firma real para `en_US`:

```text
fake.iosPlatformToken() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.iosPlatformToken()
print(type(value).__name__, value)
```

<a id="faker-ipv4"></a>

## `ipv4`

`ipv4` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def ipv4(network: bool=..., address_class: str | None=..., private: str | None=...) -> str
```

Firma real para `en_US`:

```text
fake.ipv4(network: bool = False, address_class: str | None = None, private: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `network` | Devuelve especificación de red en lugar de dirección host. |
| `address_class` | Clase de red IPv4 que restringe el rango generado. |
| `private` | Selecciona si el rango IPv4 debe ser privado cuando no es None. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ipv4()
print(type(value).__name__, value)
```

<a id="faker-ipv4networkclass"></a>

## `ipv4NetworkClass`

`ipv4NetworkClass` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def ipv4NetworkClass() -> str
```

Firma real para `en_US`:

```text
fake.ipv4NetworkClass() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ipv4NetworkClass()
print(type(value).__name__, value)
```

<a id="faker-ipv4private"></a>

## `ipv4Private`

`ipv4Private` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def ipv4Private(network: bool=..., address_class: str | None=...) -> str
```

Firma real para `en_US`:

```text
fake.ipv4Private(network: bool = False, address_class: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `network` | Devuelve especificación de red en lugar de dirección host. |
| `address_class` | Clase de red IPv4 que restringe el rango generado. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ipv4Private()
print(type(value).__name__, value)
```

<a id="faker-ipv4public"></a>

## `ipv4Public`

`ipv4Public` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def ipv4Public(network: bool=..., address_class: str | None=...) -> str
```

Firma real para `en_US`:

```text
fake.ipv4Public(network: bool = False, address_class: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `network` | Devuelve especificación de red en lugar de dirección host. |
| `address_class` | Clase de red IPv4 que restringe el rango generado. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ipv4Public()
print(type(value).__name__, value)
```

<a id="faker-ipv6"></a>

## `ipv6`

`ipv6` genera direcciones y formatos de Internet para datos de prueba; generar una cadena no abre una conexión.

Contrato tipado de Orionis:

```text
def ipv6(network: bool=...) -> str
```

Firma real para `en_US`:

```text
fake.ipv6(network: bool = False) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `network` | Devuelve especificación de red en lugar de dirección host. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ipv6()
print(type(value).__name__, value)
```

<a id="faker-isbn10"></a>

## `isbn10`

`isbn10` genera identificadores de publicaciones para catálogos de prueba.

Contrato tipado de Orionis:

```text
def isbn10(separator: str=...) -> str
```

Firma real para `en_US`:

```text
fake.isbn10(separator: str = '-') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `separator` | Separador textual del formato. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.isbn10()
print(type(value).__name__, value)
```

<a id="faker-isbn13"></a>

## `isbn13`

`isbn13` genera identificadores de publicaciones para catálogos de prueba.

Contrato tipado de Orionis:

```text
def isbn13(separator: str=...) -> str
```

Firma real para `en_US`:

```text
fake.isbn13(separator: str = '-') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `separator` | Separador textual del formato. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.isbn13()
print(type(value).__name__, value)
```

<a id="faker-isleapyear"></a>

## `isLeapYear`

Comprueba si el año suministrado es bisiesto; devuelve bool y requiere el locale que publica este helper.

Contrato tipado de Orionis:

```text
def isLeapYear(year: int) -> bool
```

Firma real para `it_IT`:

```text
fake.isLeapYear(year: int) -> bool
```

| Parámetro | Propósito |
| --- | --- |
| `year` | Año que genera o evalúa este proveedor. |

Disponibilidad verificada: 1 locale. Locales de ejemplo: `it_IT`.

```python
fake = SampleFactory(locale="it_IT", seed=7).fake
value = fake.isLeapYear(year=2024)
print(type(value).__name__, value)
```

<a id="faker-iso8601"></a>

## `iso8601`

`iso8601` genera fechas, horas e intervalos para fixtures temporales.

Contrato tipado de Orionis:

```text
def iso8601(tzinfo: datetime.tzinfo | None=..., end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=..., sep: str=..., timespec: str=...) -> str
```

Firma real para `en_US`:

```text
fake.iso8601(tzinfo: datetime.tzinfo | None = None, end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, sep: str = 'T', timespec: str = 'auto') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `tzinfo` | Al omitirlo se usa la zona horaria de la aplicación. Un valor explícito, incluido `None`, se pasa al proveedor. |
| `end_datetime` | Límite final datetime del intervalo. |
| `sep` | Separador del formato. |
| `timespec` | Precisión temporal del texto ISO 8601. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.iso8601(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-items"></a>

## `items`

Devuelve pares (locale, generador nativo) del backend. Para generar datos usa fake o fake[locale]; estos pares son introspección y contienen objetos nativos.

Helper accesible por el despacho dinámico de la fachada; no está declarado en `_ProviderMethods`.

Firma real para `en_US`:

```text
fake.items() -> 'list[tuple[str, Generator | Faker]]'
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = [(locale, type(generator).__name__) for locale, generator in fake.items()]
print(type(value).__name__, value)
```

<a id="faker-itin"></a>

## `itin`

`itin` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def itin() -> str
```

Firma real para `en_US`:

```text
fake.itin() -> str
```

Disponibilidad verificada: 51 locales. Locales de ejemplo: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.itin()
print(type(value).__name__, value)
```

<a id="faker-jan"></a>

## `jan`

`jan` genera códigos de producto y dígitos de control para catálogos de prueba.

Contrato tipado de Orionis:

```text
def jan(length: int=...) -> str
```

Firma real para `ja_JP`:

```text
fake.jan(length: int = 13) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `length` | Longitud/tamaño del valor; la unidad depende de este proveedor. |

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.jan()
print(type(value).__name__, value)
```

<a id="faker-jan13"></a>

## `jan13`

`jan13` genera códigos de producto y dígitos de control para catálogos de prueba.

Contrato tipado de Orionis:

```text
def jan13() -> str
```

Firma real para `ja_JP`:

```text
fake.jan13() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.jan13()
print(type(value).__name__, value)
```

<a id="faker-jan8"></a>

## `jan8`

`jan8` genera códigos de producto y dígitos de control para catálogos de prueba.

Contrato tipado de Orionis:

```text
def jan8() -> str
```

Firma real para `ja_JP`:

```text
fake.jan8() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.jan8()
print(type(value).__name__, value)
```

<a id="faker-job"></a>

## `job`

`job` genera puestos laborales para perfiles de ejemplo.

Contrato tipado de Orionis:

```text
def job() -> str
```

Firma real para `en_US`:

```text
fake.job() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.job()
print(type(value).__name__, value)
```

<a id="faker-jobfemale"></a>

## `jobFemale`

`jobFemale` genera puestos laborales para perfiles de ejemplo.

Contrato tipado de Orionis:

```text
def jobFemale() -> str
```

Firma real para `en_US`:

```text
fake.jobFemale() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.jobFemale()
print(type(value).__name__, value)
```

<a id="faker-jobmale"></a>

## `jobMale`

`jobMale` genera puestos laborales para perfiles de ejemplo.

Contrato tipado de Orionis:

```text
def jobMale() -> str
```

Firma real para `en_US`:

```text
fake.jobMale() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.jobMale()
print(type(value).__name__, value)
```

<a id="faker-json"></a>

## `json`

Devuelve texto JSON; data_columns determina la estructura y cls un encoder JSON opcional.

Contrato tipado de Orionis:

```text
def json(data_columns: list | None=..., num_rows: int=..., indent: int | None=..., cls: type[encoder.JSONEncoder] | None=...) -> str
```

Firma real para `en_US`:

```text
fake.json(data_columns: List | None = None, num_rows: int = 10, indent: int | None = None, cls: Type[json.encoder.JSONEncoder] | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `data_columns` | Definición de estructura, columnas o tokens generadores. |
| `num_rows` | Cantidad de filas de datos serializados. |
| `indent` | Indentación de JSON o None para formato compacto. |
| `cls` | Clase encoder JSON. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.json(num_rows=2)
print(type(value).__name__, value)
```

<a id="faker-jsonbytes"></a>

## `jsonBytes`

Genera JSON codificado como bytes en lugar de str.

Contrato tipado de Orionis:

```text
def jsonBytes(data_columns: list | None=..., num_rows: int=..., indent: int | None=..., cls: type[encoder.JSONEncoder] | None=...) -> bytes
```

Firma real para `en_US`:

```text
fake.jsonBytes(data_columns: List | None = None, num_rows: int = 10, indent: int | None = None, cls: Type[json.encoder.JSONEncoder] | None = None) -> bytes
```

| Parámetro | Propósito |
| --- | --- |
| `data_columns` | Definición de estructura, columnas o tokens generadores. |
| `num_rows` | Cantidad de filas de datos serializados. |
| `indent` | Indentación de JSON o None para formato compacto. |
| `cls` | Clase encoder JSON. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.jsonBytes(num_rows=2)
print(type(value).__name__, value)
```

<a id="faker-kana"></a>

## `kana`

`kana` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def kana() -> str
```

Firma real para `ja_JP`:

```text
fake.kana() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.kana()
print(type(value).__name__, value)
```

<a id="faker-kananame"></a>

## `kanaName`

`kanaName` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def kanaName() -> str
```

Firma real para `ja_JP`:

```text
fake.kanaName() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.kanaName()
print(type(value).__name__, value)
```

<a id="faker-kananamefemale"></a>

## `kanaNameFemale`

`kanaNameFemale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def kanaNameFemale() -> str
```

Firma real para `ja_JP`:

```text
fake.kanaNameFemale() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.kanaNameFemale()
print(type(value).__name__, value)
```

<a id="faker-kananamemale"></a>

## `kanaNameMale`

`kanaNameMale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def kanaNameMale() -> str
```

Firma real para `ja_JP`:

```text
fake.kanaNameMale() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.kanaNameMale()
print(type(value).__name__, value)
```

<a id="faker-kpp"></a>

## `kpp`

`kpp` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def kpp() -> str
```

Firma real para `ru_RU`:

```text
fake.kpp() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.kpp()
print(type(value).__name__, value)
```

<a id="faker-kvnr"></a>

## `kvnr`

`kvnr` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def kvnr() -> str
```

Firma real para `de_DE`:

```text
fake.kvnr() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `de`, `de_DE`.

```python
fake = SampleFactory(locale="de_DE", seed=7).fake
value = fake.kvnr()
print(type(value).__name__, value)
```

<a id="faker-landaddress"></a>

## `landAddress`

`landAddress` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def landAddress() -> str
```

Firma real para `ko_KR`:

```text
fake.landAddress() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.landAddress()
print(type(value).__name__, value)
```

<a id="faker-landlinecode"></a>

## `landlineCode`

`landlineCode` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def landlineCode() -> str
```

Firma real para `de_CH`:

```text
fake.landlineCode() -> str
```

Disponibilidad verificada: 2 locales. Locales de ejemplo: `de_CH`, `es_CL`.

```python
fake = SampleFactory(locale="de_CH", seed=7).fake
value = fake.landlineCode()
print(type(value).__name__, value)
```

<a id="faker-landlinenumber"></a>

## `landlineNumber`

`landlineNumber` genera números telefónicos ficticios con formatos locales.

Contrato tipado de Orionis:

```text
def landlineNumber() -> str
```

Firma real para `az_AZ`:

```text
fake.landlineNumber() -> str
```

Disponibilidad verificada: 4 locales. Locales de ejemplo: `az_AZ`, `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.landlineNumber()
print(type(value).__name__, value)
```

<a id="faker-landnumber"></a>

## `landNumber`

`landNumber` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def landNumber() -> str
```

Firma real para `ko_KR`:

```text
fake.landNumber() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.landNumber()
print(type(value).__name__, value)
```

<a id="faker-languagecode"></a>

## `languageCode`

`languageCode` devuelve el valor simulado de este proveedor local.

Contrato tipado de Orionis:

```text
def languageCode() -> str
```

Firma real para `en_US`:

```text
fake.languageCode() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.languageCode()
print(type(value).__name__, value)
```

<a id="faker-languagename"></a>

## `languageName`

`languageName` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def languageName() -> str
```

Firma real para `en_US`:

```text
fake.languageName() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.languageName()
print(type(value).__name__, value)
```

<a id="faker-largecompany"></a>

## `largeCompany`

`largeCompany` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def largeCompany() -> str
```

Firma real para `az_AZ`:

```text
fake.largeCompany() -> str
```

Disponibilidad verificada: 4 locales. Locales de ejemplo: `az_AZ`, `nl_NL`, `ru_RU`, `tr_TR`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.largeCompany()
print(type(value).__name__, value)
```

<a id="faker-lastkananame"></a>

## `lastKanaName`

`lastKanaName` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastKanaName() -> str
```

Firma real para `ja_JP`:

```text
fake.lastKanaName() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.lastKanaName()
print(type(value).__name__, value)
```

<a id="faker-lastname"></a>

## `lastName`

`lastName` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastName() -> str
```

Firma real para `en_US`:

```text
fake.lastName() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.lastName()
print(type(value).__name__, value)
```

<a id="faker-lastnamecommon"></a>

## `lastNameCommon`

`lastNameCommon` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastNameCommon() -> str
```

Firma real para `bn_BD`:

```text
fake.lastNameCommon() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `bn_BD`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.lastNameCommon()
print(type(value).__name__, value)
```

<a id="faker-lastnameest"></a>

## `lastNameEst`

`lastNameEst` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastNameEst() -> str
```

Firma real para `et_EE`:

```text
fake.lastNameEst() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `et_EE`.

```python
fake = SampleFactory(locale="et_EE", seed=7).fake
value = fake.lastNameEst()
print(type(value).__name__, value)
```

<a id="faker-lastnamefemale"></a>

## `lastNameFemale`

`lastNameFemale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastNameFemale() -> str
```

Firma real para `en_US`:

```text
fake.lastNameFemale() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.lastNameFemale()
print(type(value).__name__, value)
```

<a id="faker-lastnamefemaleislamic"></a>

## `lastNameFemaleIslamic`

`lastNameFemaleIslamic` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastNameFemaleIslamic() -> str
```

Firma real para `bn_BD`:

```text
fake.lastNameFemaleIslamic() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `bn_BD`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.lastNameFemaleIslamic()
print(type(value).__name__, value)
```

<a id="faker-lastnamehinduism"></a>

## `lastNameHinduism`

`lastNameHinduism` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastNameHinduism() -> str
```

Firma real para `bn_BD`:

```text
fake.lastNameHinduism() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `bn_BD`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.lastNameHinduism()
print(type(value).__name__, value)
```

<a id="faker-lastnameislamic"></a>

## `lastNameIslamic`

`lastNameIslamic` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastNameIslamic() -> str
```

Firma real para `bn_BD`:

```text
fake.lastNameIslamic() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `bn_BD`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.lastNameIslamic()
print(type(value).__name__, value)
```

<a id="faker-lastnamemale"></a>

## `lastNameMale`

`lastNameMale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastNameMale() -> str
```

Firma real para `en_US`:

```text
fake.lastNameMale() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.lastNameMale()
print(type(value).__name__, value)
```

<a id="faker-lastnamenonbinary"></a>

## `lastNameNonbinary`

`lastNameNonbinary` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastNameNonbinary() -> str
```

Firma real para `en_US`:

```text
fake.lastNameNonbinary() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.lastNameNonbinary()
print(type(value).__name__, value)
```

<a id="faker-lastnamepair"></a>

## `lastNamePair`

`lastNamePair` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastNamePair() -> tuple[str, str, str]
```

Firma real para `ja_JP`:

```text
fake.lastNamePair() -> Tuple[str, str, str]
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.lastNamePair()
print(type(value).__name__, value)
```

<a id="faker-lastnamerus"></a>

## `lastNameRus`

`lastNameRus` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastNameRus() -> str
```

Firma real para `et_EE`:

```text
fake.lastNameRus() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `et_EE`.

```python
fake = SampleFactory(locale="et_EE", seed=7).fake
value = fake.lastNameRus()
print(type(value).__name__, value)
```

<a id="faker-lastnameuniquetofemale"></a>

## `lastNameUniqueToFemale`

`lastNameUniqueToFemale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastNameUniqueToFemale() -> str
```

Firma real para `az_AZ`:

```text
fake.lastNameUniqueToFemale() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.lastNameUniqueToFemale()
print(type(value).__name__, value)
```

<a id="faker-lastnameuniquetomale"></a>

## `lastNameUniqueToMale`

`lastNameUniqueToMale` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastNameUniqueToMale() -> str
```

Firma real para `az_AZ`:

```text
fake.lastNameUniqueToMale() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.lastNameUniqueToMale()
print(type(value).__name__, value)
```

<a id="faker-lastnameunisex"></a>

## `lastNameUnisex`

`lastNameUnisex` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastNameUnisex() -> str
```

Firma real para `az_AZ`:

```text
fake.lastNameUnisex() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.lastNameUnisex()
print(type(value).__name__, value)
```

<a id="faker-lastromanizedname"></a>

## `lastRomanizedName`

`lastRomanizedName` genera nombres y componentes de identidad para perfiles de prueba.

Contrato tipado de Orionis:

```text
def lastRomanizedName() -> str
```

Firma real para `ja_JP`:

```text
fake.lastRomanizedName() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `ja_JP`, `zh_CN`, `zh_TW`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.lastRomanizedName()
print(type(value).__name__, value)
```

<a id="faker-latitude"></a>

## `latitude`

`latitude` genera coordenadas y ubicaciones para datos geográficos de prueba.

Contrato tipado de Orionis:

```text
def latitude() -> Decimal
```

Firma real para `en_US`:

```text
fake.latitude() -> decimal.Decimal
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.latitude()
print(type(value).__name__, value)
```

<a id="faker-latlng"></a>

## `latlng`

`latlng` genera coordenadas y ubicaciones para datos geográficos de prueba.

Contrato tipado de Orionis:

```text
def latlng() -> tuple[Decimal, Decimal]
```

Firma real para `en_US`:

```text
fake.latlng() -> Tuple[decimal.Decimal, decimal.Decimal]
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.latlng()
print(type(value).__name__, value)
```

<a id="faker-legalpersonnit"></a>

## `legalPersonNit`

`legalPersonNit` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def legalPersonNit() -> str
```

Firma real para `es_CO`:

```text
fake.legalPersonNit() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_CO`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.legalPersonNit()
print(type(value).__name__, value)
```

<a id="faker-legalpersonnitwithcheckdigit"></a>

## `legalPersonNitWithCheckDigit`

`legalPersonNitWithCheckDigit` genera identificadores administrativos o fiscales ficticios; el formato depende del país.

Contrato tipado de Orionis:

```text
def legalPersonNitWithCheckDigit() -> str
```

Firma real para `es_CO`:

```text
fake.legalPersonNitWithCheckDigit() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_CO`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.legalPersonNitWithCheckDigit()
print(type(value).__name__, value)
```

<a id="faker-lexify"></a>

## `lexify`

Sustituye los marcadores `?` por letras de `letters`.

Contrato tipado de Orionis:

```text
def lexify(text: str=..., letters: str=...) -> str
```

Firma real para `en_US`:

```text
fake.lexify(text: str = '????', letters: str = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ') -> str
```

| Parámetro | Propósito |
| --- | --- |
| `text` | Plantilla o texto que procesará el proveedor. |
| `letters` | Población de caracteres alfabéticos. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.lexify()
print(type(value).__name__, value)
```

<a id="faker-licenseplate"></a>

## `licensePlate`

`licensePlate` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlate() -> str
```

Firma real para `en_US`:

```text
fake.licensePlate() -> str
```

`ar_SA`:

```text
fake.licensePlate(ar: bool = True) -> str
```

`uk_UA`:

```text
fake.licensePlate(region_name: str | None = None, temporary_plate: bool = False) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `ar` | Selecciona la representación árabe de la matrícula en el locale que expone esta opción. |
| `region_name` | Nombre de la región usado para formar la matrícula local. |
| `temporary_plate` | Solicita matrícula temporal en el locale que admite esta variante. |

Variantes reales por locale:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ` y 102 más:

```text
fake.licensePlate() -> str
```

`ar_SA`:

```text
fake.licensePlate(ar: bool = True) -> str
```

`uk_UA`:

```text
fake.licensePlate(region_name: str | None = None, temporary_plate: bool = False) -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.licensePlate()
print(type(value).__name__, value)
```

<a id="faker-licenseplatear"></a>

## `licensePlateAr`

`licensePlateAr` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateAr() -> str
```

Firma real para `ar_SA`:

```text
fake.licensePlateAr() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ar_SA`.

```python
fake = SampleFactory(locale="ar_SA", seed=7).fake
value = fake.licensePlateAr()
print(type(value).__name__, value)
```

<a id="faker-licenseplatebyprovince"></a>

## `licensePlateByProvince`

`licensePlateByProvince` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateByProvince(province_prefix: str | None=...) -> str
```

Firma real para `es_ES`:

```text
fake.licensePlateByProvince(province_prefix: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `province_prefix` | Prefijo de provincia admitido por el locale. |

Disponibilidad verificada: 2 locales. Locales de ejemplo: `es_ES`, `es`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.licensePlateByProvince()
print(type(value).__name__, value)
```

<a id="faker-licenseplatebystate"></a>

## `licensePlateByState`

`licensePlateByState` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateByState(state_abbr: str | None=...) -> str
```

Firma real para `es_MX`:

```text
fake.licensePlateByState(state_abbr: str | None = None) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `state_abbr` | Abreviatura del estado para restringir el resultado local. |

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.licensePlateByState()
print(type(value).__name__, value)
```

<a id="faker-licenseplatecar"></a>

## `licensePlateCar`

`licensePlateCar` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateCar() -> str
```

Firma real para `nl_NL`:

```text
fake.licensePlateCar() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `nl_NL`.

```python
fake = SampleFactory(locale="nl_NL", seed=7).fake
value = fake.licensePlateCar()
print(type(value).__name__, value)
```

<a id="faker-licenseplatecdmx"></a>

## `licensePlateCdmx`

`licensePlateCdmx` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateCdmx() -> str
```

Firma real para `es_MX`:

```text
fake.licensePlateCdmx() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.licensePlateCdmx()
print(type(value).__name__, value)
```

<a id="faker-licenseplatediplomatic"></a>

## `licensePlateDiplomatic`

`licensePlateDiplomatic` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateDiplomatic() -> str
```

Firma real para `es_CL`:

```text
fake.licensePlateDiplomatic() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.licensePlateDiplomatic()
print(type(value).__name__, value)
```

<a id="faker-licenseplateen"></a>

## `licensePlateEn`

`licensePlateEn` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateEn() -> str
```

Firma real para `ar_SA`:

```text
fake.licensePlateEn() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `ar_SA`.

```python
fake = SampleFactory(locale="ar_SA", seed=7).fake
value = fake.licensePlateEn()
print(type(value).__name__, value)
```

<a id="faker-licenseplatemercosur"></a>

## `licensePlateMercosur`

`licensePlateMercosur` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateMercosur() -> str
```

Firma real para `es_AR`:

```text
fake.licensePlateMercosur() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.licensePlateMercosur()
print(type(value).__name__, value)
```

<a id="faker-licenseplatemotorbike"></a>

## `licensePlateMotorbike`

`licensePlateMotorbike` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateMotorbike() -> str
```

Firma real para `nl_NL`:

```text
fake.licensePlateMotorbike() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `nl_NL`.

```python
fake = SampleFactory(locale="nl_NL", seed=7).fake
value = fake.licensePlateMotorbike()
print(type(value).__name__, value)
```

<a id="faker-licenseplatenew"></a>

## `licensePlateNew`

`licensePlateNew` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateNew() -> str
```

Firma real para `es_CL`:

```text
fake.licensePlateNew() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.licensePlateNew()
print(type(value).__name__, value)
```

<a id="faker-licenseplateold"></a>

## `licensePlateOld`

`licensePlateOld` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateOld() -> str
```

Firma real para `es_AR`:

```text
fake.licensePlateOld() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `es_AR`, `es_CL`, `es_MX`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.licensePlateOld()
print(type(value).__name__, value)
```

<a id="faker-licenseplatepolice"></a>

## `licensePlatePolice`

`licensePlatePolice` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlatePolice() -> str
```

Firma real para `es_CL`:

```text
fake.licensePlatePolice() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.licensePlatePolice()
print(type(value).__name__, value)
```

<a id="faker-licenseplateregexformats"></a>

## `licensePlateRegexFormats`

`licensePlateRegexFormats` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateRegexFormats() -> list[str]
```

Firma real para `pl_PL`:

```text
fake.licensePlateRegexFormats() -> List[str]
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.licensePlateRegexFormats()
print(type(value).__name__, value)
```

<a id="faker-licenseplatestate"></a>

## `licensePlateState`

`licensePlateState` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateState() -> str
```

Firma real para `es_MX`:

```text
fake.licensePlateState() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.licensePlateState()
print(type(value).__name__, value)
```

<a id="faker-licenseplatestateabbr"></a>

## `licensePlateStateAbbr`

`licensePlateStateAbbr` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateStateAbbr() -> str
```

Firma real para `es_MX`:

```text
fake.licensePlateStateAbbr() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.licensePlateStateAbbr()
print(type(value).__name__, value)
```

<a id="faker-licenseplatetemporary"></a>

## `licensePlateTemporary`

`licensePlateTemporary` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateTemporary() -> str
```

Firma real para `es_CL`:

```text
fake.licensePlateTemporary() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.licensePlateTemporary()
print(type(value).__name__, value)
```

<a id="faker-licenseplateunified"></a>

## `licensePlateUnified`

`licensePlateUnified` genera matrículas e identificadores de vehículos para ejemplos y fixtures.

Contrato tipado de Orionis:

```text
def licensePlateUnified() -> str
```

Firma real para `es_ES`:

```text
fake.licensePlateUnified() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `es_ES`, `es`, `es_MX`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.licensePlateUnified()
print(type(value).__name__, value)
```

<a id="faker-lineaddress"></a>

## `lineAddress`

`lineAddress` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def lineAddress() -> str
```

Firma real para `el_GR`:

```text
fake.lineAddress() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `el_GR`.

```python
fake = SampleFactory(locale="el_GR", seed=7).fake
value = fake.lineAddress()
print(type(value).__name__, value)
```

<a id="faker-linuxplatformtoken"></a>

## `linuxPlatformToken`

`linuxPlatformToken` genera cadenas y componentes User-Agent para simular clientes.

Contrato tipado de Orionis:

```text
def linuxPlatformToken() -> str
```

Firma real para `en_US`:

```text
fake.linuxPlatformToken() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.linuxPlatformToken()
print(type(value).__name__, value)
```

<a id="faker-linuxprocessor"></a>

## `linuxProcessor`

`linuxProcessor` genera cadenas y componentes User-Agent para simular clientes.

Contrato tipado de Orionis:

```text
def linuxProcessor() -> str
```

Firma real para `en_US`:

```text
fake.linuxProcessor() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.linuxProcessor()
print(type(value).__name__, value)
```

<a id="faker-locale"></a>

## `locale`

`locale` devuelve el valor simulado de este proveedor local.

Contrato tipado de Orionis:

```text
def locale() -> str
```

Firma real para `en_US`:

```text
fake.locale() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.locale()
print(type(value).__name__, value)
```

<a id="faker-localizedean"></a>

## `localizedEan`

`localizedEan` genera códigos de producto y dígitos de control para catálogos de prueba.

Contrato tipado de Orionis:

```text
def localizedEan(length: int=...) -> str
```

Firma real para `en_US`:

```text
fake.localizedEan(length: int = 13) -> str
```

| Parámetro | Propósito |
| --- | --- |
| `length` | Longitud/tamaño del valor; la unidad depende de este proveedor. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.localizedEan()
print(type(value).__name__, value)
```

<a id="faker-localizedean13"></a>

## `localizedEan13`

`localizedEan13` genera códigos de producto y dígitos de control para catálogos de prueba.

Contrato tipado de Orionis:

```text
def localizedEan13() -> str
```

Firma real para `en_US`:

```text
fake.localizedEan13() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.localizedEan13()
print(type(value).__name__, value)
```

<a id="faker-localizedean8"></a>

## `localizedEan8`

`localizedEan8` genera códigos de producto y dígitos de control para catálogos de prueba.

Contrato tipado de Orionis:

```text
def localizedEan8() -> str
```

Firma real para `en_US`:

```text
fake.localizedEan8() -> str
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.localizedEan8()
print(type(value).__name__, value)
```

<a id="faker-locallatitude"></a>

## `localLatitude`

`localLatitude` genera coordenadas y ubicaciones para datos geográficos de prueba.

Contrato tipado de Orionis:

```text
def localLatitude() -> Decimal
```

Firma real para `de_AT`:

```text
fake.localLatitude() -> decimal.Decimal
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `de_AT`, `el_GR`, `mk_MK`.

```python
fake = SampleFactory(locale="de_AT", seed=7).fake
value = fake.localLatitude()
print(type(value).__name__, value)
```

<a id="faker-locallatlng"></a>

## `localLatlng`

`localLatlng` genera coordenadas y ubicaciones para datos geográficos de prueba.

Contrato tipado de Orionis:

```text
def localLatlng(country_code: str=..., coords_only: bool=...) -> tuple[str, ...] | None
```

Firma real para `en_US`:

```text
fake.localLatlng(country_code: str = 'US', coords_only: bool = False) -> Tuple[str, ...] | None
```

`bn_BD`:

```text
fake.localLatlng(country_code: str = 'BD', coords_only: bool = False) -> Tuple[str, ...] | None
```

`el_GR`:

```text
fake.localLatlng(*args: Any, **kwargs: Any) -> Tuple[str, str]
```

| Parámetro | Propósito |
| --- | --- |
| `country_code` | Código de país para la selección localizada. |
| `coords_only` | Devuelve solo coordenadas, sin metadatos de localidad. |

Variantes reales por locale:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ` y 102 más:

```text
fake.localLatlng(country_code: str = 'US', coords_only: bool = False) -> Tuple[str, ...] | None
```

`bn_BD`:

```text
fake.localLatlng(country_code: str = 'BD', coords_only: bool = False) -> Tuple[str, ...] | None
```

`el_GR`:

```text
fake.localLatlng(*args: Any, **kwargs: Any) -> Tuple[str, str]
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.localLatlng()
print(type(value).__name__, value)
```

<a id="faker-locallongitude"></a>

## `localLongitude`

`localLongitude` genera coordenadas y ubicaciones para datos geográficos de prueba.

Contrato tipado de Orionis:

```text
def localLongitude() -> Decimal
```

Firma real para `de_AT`:

```text
fake.localLongitude() -> decimal.Decimal
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `de_AT`, `el_GR`, `mk_MK`.

```python
fake = SampleFactory(locale="de_AT", seed=7).fake
value = fake.localLongitude()
print(type(value).__name__, value)
```

<a id="faker-localregon"></a>

## `localRegon`

`localRegon` genera nombres y expresiones empresariales para entidades de prueba.

Contrato tipado de Orionis:

```text
def localRegon() -> str
```

Firma real para `pl_PL`:

```text
fake.localRegon() -> str
```

Disponibilidad verificada: 1 locale. Locales de ejemplo: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.localRegon()
print(type(value).__name__, value)
```

<a id="faker-locationonland"></a>

## `locationOnLand`

`locationOnLand` genera coordenadas y ubicaciones para datos geográficos de prueba.

Contrato tipado de Orionis:

```text
def locationOnLand(coords_only: bool=...) -> tuple[str, ...]
```

Firma real para `en_US`:

```text
fake.locationOnLand(coords_only: bool = False) -> Tuple[str, ...]
```

| Parámetro | Propósito |
| --- | --- |
| `coords_only` | Devuelve solo coordenadas, sin metadatos de localidad. |

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.locationOnLand()
print(type(value).__name__, value)
```

<a id="faker-longitude"></a>

## `longitude`

`longitude` genera coordenadas y ubicaciones para datos geográficos de prueba.

Contrato tipado de Orionis:

```text
def longitude() -> Decimal
```

Firma real para `en_US`:

```text
fake.longitude() -> decimal.Decimal
```

Disponibilidad verificada: 111 locales. Locales de ejemplo: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.longitude()
print(type(value).__name__, value)
```

<a id="faker-luzonprovince"></a>

## `luzonProvince`

`luzonProvince` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def luzonProvince() -> str
```

Firma real para `en_PH`:

```text
fake.luzonProvince() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.luzonProvince()
print(type(value).__name__, value)
```

<a id="faker-luzonprovinceaddress"></a>

## `luzonProvinceAddress`

`luzonProvinceAddress` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def luzonProvinceAddress() -> str
```

Firma real para `en_PH`:

```text
fake.luzonProvinceAddress() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.luzonProvinceAddress()
print(type(value).__name__, value)
```

<a id="faker-luzonprovincepostcode"></a>

## `luzonProvincePostcode`

`luzonProvincePostcode` genera direcciones y divisiones geográficas para formularios, entregas y perfiles de prueba.

Contrato tipado de Orionis:

```text
def luzonProvincePostcode() -> str
```

Firma real para `en_PH`:

```text
fake.luzonProvincePostcode() -> str
```

Disponibilidad verificada: 3 locales. Locales de ejemplo: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.luzonProvincePostcode()
print(type(value).__name__, value)
```

## Preparar los ejemplos

**Runner CLI opcional.** Copia este módulo solo si quieres ejecutar sin adaptar cada entrada literal del catálogo; su modelo es metadata de prueba, no un modelo que requiera tu aplicación.

Usa la [aplicación actual con Faker](/es/faker#faker-demo) y conserva el backend instalado y su lockfile. El catálogo 40.69.0 es una referencia versionada, no una instrucción de sustituir la dependencia. Un locale identifica idioma/país, como `en_US` o `es_CO`; no es la zona horaria de la aplicación.

Guarda este **comando nativo completo** como `app/console/commands/docs_faker_reference_command.py` en la raíz del proyecto. El modelo solo aporta metadatos a la factory: no requiere tabla, conexión, migración, ruta HTTP ni arranque de la aplicación. Acceder a `factory.fake` no ejecuta `definition()` ni persiste modelos.

```python
"""Generate catalog values inside the current application without writing records."""

from typing import ClassVar
from orionis.orm import Integer, Model, String
from orionis.orm.factories import Factory
from orionis.console.base import BaseCommand


class SampleRecord(Model):
    """Describe the in-memory model required by the sample factory."""

    id = Integer().primary().autoIncrement()
    value = String(180)
    timestamps: ClassVar[bool] = False
    fillable: ClassVar[list[str]] = ["value"]


class SampleFactory(Factory[SampleRecord]):
    """Supply a typed Faker instance without creating database rows."""

    model = SampleRecord

    def definition(self) -> dict[str, object]:
        """Build the sample model's assignable attributes.

        Returns
        -------
        dict of str to object
            One generated word for the declared value column.
        """
        return {"value": self.fake.word()}


class DocsFakerReferenceCommand(BaseCommand):
    """Run the documented exercise in the configured application."""

    signature: str = "docs:faker-reference"
    description: str = "Run the documentation exercise."
    timestamps: bool = False

    async def handle(self) -> int:
        """Run the example inside the current application runtime.

        Returns
        -------
        int
            Zero after the documented checks complete.
        """
        fake = SampleFactory(locale="en_US", seed=7).fake
        value = fake.word()
        # Print only synthetic demonstration results through the CLI output stream.
        print(type(value).__name__, value)  # noqa: T201
        return 0
```

Ejecútalo desde esa raíz:

```shell
uv run orionis docs:faker-reference
```

La salida comienza con `str`, seguido de una palabra generada. Para ejecutar una entrada, reemplaza **solo las tres instrucciones de ejemplo dentro de `handle()`** (`fake`, `value` y `print`), conservando su sangría por su bloque Python completo; conserva imports, modelo y factory. Ejecuta otra vez el mismo comando. Cada entrada selecciona un locale compatible verificado y una semilla e imprime el tipo y el valor del resultado. El ejemplo de imágenes imprime el número de bytes en lugar del contenido binario. Las entradas son independientes: no requieren ejecutar fragmentos anteriores.

Cada entrada incluye los imports de datetime adicionales que necesita. Cópialos al grupo de imports del módulo; dentro de `handle()`, sustituye las tres instrucciones de muestra por las instrucciones ejecutables de la entrada, conservando la indentación. La plantilla no importa nombres datetime sin utilizarlos.

Los ejemplos temporales que aceptan `tzinfo` pasan `UTC` explícitamente para declarar su política temporal dentro del comando. En una aplicación iniciada, omitirlo utiliza la zona horaria de Orionis para proveedores temporales nativos; `tzinfo=None` solicita explícitamente el comportamiento naive/nativo del backend. Una semilla no congela el reloj: los rangos relativos y los proveedores basados en la fecha actual pueden cambiar otro día.

Cada entrada conserva el contrato tipado de Orionis y muestra defaults concretos para un locale, seguidos de otras variantes cuando existen. **`...` en una declaración tipada indica que el stub no especifica el valor predeterminado**; no es un argumento que debas pasar. Los métodos usan camelCase, mientras que los argumentos conservan sus nombres nativos. Un método ausente en un locale produce `AttributeError`; el fallback del constructor para locales no admitidos no añade un proveedor ausente.

Los tipos `T` y `TEnum` conservan el tipo de los valores/Enum recibidos. `Callable`, `Iterable`, `Sequence`, `Collection`, `Any`, `Decimal`, `UUID` y `datetime` describen resultados Python, no casts ORM ni codificación JSON automática. Convierte/codifica los valores deliberadamente al construir respuestas. Un nombre de archivo, URL o dirección generado es un dato: no crea archivos ni abre conexiones de red.

Los proveedores propagan sus errores de parámetros y formato. Generar imágenes requiere Pillow de forma opcional, y generar XML requiere xmltodict; instálalos solo al utilizar esos proveedores. La [guía de uso](/es/faker) explica las vistas unique/optional, la extensión y el uso en desarrollo. La unicidad se limita a la instancia y necesita argumentos de llamada hashables. El backend convierte resultados dict/list/set recursivamente para compararlos, pero otras estructuras anidadas no hashables aún pueden fallar. No sustituye una restricción de la base de datos. Estos ejemplos no acreditan que cada proveedor exista en todo locale ni que ningún identificador coincida con una persona real.
