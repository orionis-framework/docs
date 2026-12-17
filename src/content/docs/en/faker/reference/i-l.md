---
title: "Faker: providers I–L"
description: "Signatures, parameters, locales and examples for providers I-L."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


This reference covers **100 public names** in the I-L range. For Orionis **1.16.0**, the complete catalog contains **675 typed provider methods** (**694 declarations including overloads**), **7 dynamically exposed backend helpers** and **6 additional runtime-only providers**. Availability and concrete defaults below were checked against **Faker 40.69.0 and its 111 locales**. The Orionis typing file was originally derived from Faker 40.43.0: typed declarations and installed runtime signatures are shown separately instead of assuming they always match.

In an existing factory, use `self.fake`; in a service, use an owned `Fake` generator as in the [current project’s preview](/en/faker#generate-data-from-the-current-service-and-controller). Each entry uses `SampleFactory` only as a verification-fixture alias. Retain the entry’s explicit locale and choose providers available in the installed backend. Using Faker in the application requires no new model, migration or dependency version.

## Catalog index

[A-D](/en/faker/reference/a-d) · [E-H](/en/faker/reference/e-h) · [I-L](/en/faker/reference/i-l) · [M-P](/en/faker/reference/m-p) · [Q-T](/en/faker/reference/q-t) · [U-Z](/en/faker/reference/u-z)

<a id="faker-ianaid"></a>

## `ianaId`

`ianaId` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def ianaId() -> str
```

Actual signature for `en_US`:

```text
fake.ianaId() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ianaId()
print(type(value).__name__, value)
```

<a id="faker-iban"></a>

## `iban`

`iban` generates fictional banking identifiers; formatting does not represent operational accounts.

Orionis typed contract:

```text
def iban() -> str
```

Actual signature for `en_US`:

```text
fake.iban() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.iban()
print(type(value).__name__, value)
```

<a id="faker-ide"></a>

## `ide`

`ide` generates company names and expressions for test entities.

Orionis typed contract:

```text
def ide() -> str
```

Actual signature for `fr_CH`:

```text
fake.ide() -> str
```

Verified availability: 1 locale. Example locales: `fr_CH`.

```python
fake = SampleFactory(locale="fr_CH", seed=7).fake
value = fake.ide()
print(type(value).__name__, value)
```

<a id="faker-identitycardnumber"></a>

## `identityCardNumber`

`identityCardNumber` generates names and identity components for test profiles.

Orionis typed contract:

```text
def identityCardNumber() -> str
```

Actual signature for `pl_PL`:

```text
fake.identityCardNumber() -> str
```

Verified availability: 1 locale. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.identityCardNumber()
print(type(value).__name__, value)
```

<a id="faker-idi"></a>

## `idi`

`idi` generates company names and expressions for test entities.

Orionis typed contract:

```text
def idi() -> str
```

Actual signature for `fr_CH`:

```text
fake.idi() -> str
```

Verified availability: 1 locale. Example locales: `fr_CH`.

```python
fake = SampleFactory(locale="fr_CH", seed=7).fake
value = fake.idi()
print(type(value).__name__, value)
```

<a id="faker-image"></a>

## `image`

Generates image bytes and requires Pillow. Without that dependency it raises faker.exceptions.UnsupportedFeature; some formats also depend on available codecs.

Orionis typed contract:

```text
def image(size: tuple[int, int]=..., image_format: str=..., hue: int | Sequence[int] | str | None=..., luminosity: str | None=...) -> bytes
```

Actual signature for `en_US`:

```text
fake.image(size: Tuple[int, int] = (256, 256), image_format: str = 'png', hue: int | Sequence[int] | str | None = None, luminosity: str | None = None) -> bytes
```

| Parameter | Purpose |
| --- | --- |
| `size` | Image (width, height) pair in pixels. |
| `image_format` | Image encoding format, such as png. |
| `hue` | Provider-supported hue or color family. |
| `luminosity` | Color luminosity category. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

The example catches `UnsupportedFeature` and prints `NoneType None` when Pillow is absent. To generate actual bytes, install the image dependency in this application and rerun the script; a PNG result prints `bytes` and its byte count:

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

`imageUrl` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def imageUrl(width: int | None=..., height: int | None=..., placeholder_url: str | None=...) -> str
```

Actual signature for `en_US`:

```text
fake.imageUrl(width: int | None = None, height: int | None = None, placeholder_url: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `width` | Placeholder image width in pixels. |
| `height` | Placeholder image height in pixels. |
| `placeholder_url` | URL template with {width}/{height} placeholders; only generates text, without downloading an image. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.imageUrl()
print(type(value).__name__, value)
```

<a id="faker-individualsinn"></a>

## `individualsInn`

`individualsInn` generates company names and expressions for test entities.

Orionis typed contract:

```text
def individualsInn() -> str
```

Actual signature for `ru_RU`:

```text
fake.individualsInn() -> str
```

Verified availability: 1 locale. Example locales: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.individualsInn()
print(type(value).__name__, value)
```

<a id="faker-individualsogrn"></a>

## `individualsOgrn`

`individualsOgrn` generates company names and expressions for test entities.

Orionis typed contract:

```text
def individualsOgrn() -> str
```

Actual signature for `ru_RU`:

```text
fake.individualsOgrn() -> str
```

Verified availability: 1 locale. Example locales: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.individualsOgrn()
print(type(value).__name__, value)
```

<a id="faker-initials"></a>

## `initials`

`initials` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def initials() -> str
```

Actual signature for `ar_JO`:

```text
fake.initials() -> str
```

Verified availability: 1 locale. Example locales: `ar_JO`.

```python
fake = SampleFactory(locale="ar_JO", seed=7).fake
value = fake.initials()
print(type(value).__name__, value)
```

<a id="faker-internetexplorer"></a>

## `internetExplorer`

`internetExplorer` generates User-Agent strings and components for simulated clients.

Orionis typed contract:

```text
def internetExplorer() -> str
```

Actual signature for `en_US`:

```text
fake.internetExplorer() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.internetExplorer()
print(type(value).__name__, value)
```

<a id="faker-invalidssn"></a>

## `invalidSsn`

`invalidSsn` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def invalidSsn() -> str
```

Actual signature for `en_US`:

```text
fake.invalidSsn() -> str
```

Verified availability: 51 locales. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.invalidSsn()
print(type(value).__name__, value)
```

<a id="faker-iosplatformtoken"></a>

## `iosPlatformToken`

`iosPlatformToken` generates User-Agent strings and components for simulated clients.

Orionis typed contract:

```text
def iosPlatformToken() -> str
```

Actual signature for `en_US`:

```text
fake.iosPlatformToken() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.iosPlatformToken()
print(type(value).__name__, value)
```

<a id="faker-ipv4"></a>

## `ipv4`

`ipv4` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def ipv4(network: bool=..., address_class: str | None=..., private: str | None=...) -> str
```

Actual signature for `en_US`:

```text
fake.ipv4(network: bool = False, address_class: str | None = None, private: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `network` | Returns network specification rather than a host address. |
| `address_class` | IPv4 network class restricting the generated range. |
| `private` | Selects private IPv4 range when not None. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ipv4()
print(type(value).__name__, value)
```

<a id="faker-ipv4networkclass"></a>

## `ipv4NetworkClass`

`ipv4NetworkClass` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def ipv4NetworkClass() -> str
```

Actual signature for `en_US`:

```text
fake.ipv4NetworkClass() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ipv4NetworkClass()
print(type(value).__name__, value)
```

<a id="faker-ipv4private"></a>

## `ipv4Private`

`ipv4Private` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def ipv4Private(network: bool=..., address_class: str | None=...) -> str
```

Actual signature for `en_US`:

```text
fake.ipv4Private(network: bool = False, address_class: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `network` | Returns network specification rather than a host address. |
| `address_class` | IPv4 network class restricting the generated range. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ipv4Private()
print(type(value).__name__, value)
```

<a id="faker-ipv4public"></a>

## `ipv4Public`

`ipv4Public` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def ipv4Public(network: bool=..., address_class: str | None=...) -> str
```

Actual signature for `en_US`:

```text
fake.ipv4Public(network: bool = False, address_class: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `network` | Returns network specification rather than a host address. |
| `address_class` | IPv4 network class restricting the generated range. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ipv4Public()
print(type(value).__name__, value)
```

<a id="faker-ipv6"></a>

## `ipv6`

`ipv6` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def ipv6(network: bool=...) -> str
```

Actual signature for `en_US`:

```text
fake.ipv6(network: bool = False) -> str
```

| Parameter | Purpose |
| --- | --- |
| `network` | Returns network specification rather than a host address. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.ipv6()
print(type(value).__name__, value)
```

<a id="faker-isbn10"></a>

## `isbn10`

`isbn10` generates publication identifiers for test catalogs.

Orionis typed contract:

```text
def isbn10(separator: str=...) -> str
```

Actual signature for `en_US`:

```text
fake.isbn10(separator: str = '-') -> str
```

| Parameter | Purpose |
| --- | --- |
| `separator` | Textual format separator. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.isbn10()
print(type(value).__name__, value)
```

<a id="faker-isbn13"></a>

## `isbn13`

`isbn13` generates publication identifiers for test catalogs.

Orionis typed contract:

```text
def isbn13(separator: str=...) -> str
```

Actual signature for `en_US`:

```text
fake.isbn13(separator: str = '-') -> str
```

| Parameter | Purpose |
| --- | --- |
| `separator` | Textual format separator. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.isbn13()
print(type(value).__name__, value)
```

<a id="faker-isleapyear"></a>

## `isLeapYear`

Checks whether the supplied year is a leap year; returns bool and requires a locale publishing this helper.

Orionis typed contract:

```text
def isLeapYear(year: int) -> bool
```

Actual signature for `it_IT`:

```text
fake.isLeapYear(year: int) -> bool
```

| Parameter | Purpose |
| --- | --- |
| `year` | Year generated or evaluated by this provider. |

Verified availability: 1 locale. Example locales: `it_IT`.

```python
fake = SampleFactory(locale="it_IT", seed=7).fake
value = fake.isLeapYear(year=2024)
print(type(value).__name__, value)
```

<a id="faker-iso8601"></a>

## `iso8601`

`iso8601` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def iso8601(tzinfo: datetime.tzinfo | None=..., end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=..., sep: str=..., timespec: str=...) -> str
```

Actual signature for `en_US`:

```text
fake.iso8601(tzinfo: datetime.tzinfo | None = None, end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, sep: str = 'T', timespec: str = 'auto') -> str
```

| Parameter | Purpose |
| --- | --- |
| `tzinfo` | Omit to use the application timezone. An explicit value, including `None`, is passed to the provider. |
| `end_datetime` | Ending datetime interval boundary. |
| `sep` | Format separator. |
| `timespec` | Temporal precision of ISO 8601 text. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.iso8601(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-items"></a>

## `items`

Returns backend (locale, native generator) pairs. Generate data through fake or fake[locale]; these introspection pairs contain native objects.

Helper accessible through dynamic facade dispatch; not declared in `_ProviderMethods`.

Actual signature for `en_US`:

```text
fake.items() -> 'list[tuple[str, Generator | Faker]]'
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = [(locale, type(generator).__name__) for locale, generator in fake.items()]
print(type(value).__name__, value)
```

<a id="faker-itin"></a>

## `itin`

`itin` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def itin() -> str
```

Actual signature for `en_US`:

```text
fake.itin() -> str
```

Verified availability: 51 locales. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.itin()
print(type(value).__name__, value)
```

<a id="faker-jan"></a>

## `jan`

`jan` generates product codes and check digits for test catalogs.

Orionis typed contract:

```text
def jan(length: int=...) -> str
```

Actual signature for `ja_JP`:

```text
fake.jan(length: int = 13) -> str
```

| Parameter | Purpose |
| --- | --- |
| `length` | Value length/size; units depend on this provider. |

Verified availability: 1 locale. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.jan()
print(type(value).__name__, value)
```

<a id="faker-jan13"></a>

## `jan13`

`jan13` generates product codes and check digits for test catalogs.

Orionis typed contract:

```text
def jan13() -> str
```

Actual signature for `ja_JP`:

```text
fake.jan13() -> str
```

Verified availability: 1 locale. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.jan13()
print(type(value).__name__, value)
```

<a id="faker-jan8"></a>

## `jan8`

`jan8` generates product codes and check digits for test catalogs.

Orionis typed contract:

```text
def jan8() -> str
```

Actual signature for `ja_JP`:

```text
fake.jan8() -> str
```

Verified availability: 1 locale. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.jan8()
print(type(value).__name__, value)
```

<a id="faker-job"></a>

## `job`

`job` generates job titles for sample profiles.

Orionis typed contract:

```text
def job() -> str
```

Actual signature for `en_US`:

```text
fake.job() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.job()
print(type(value).__name__, value)
```

<a id="faker-jobfemale"></a>

## `jobFemale`

`jobFemale` generates job titles for sample profiles.

Orionis typed contract:

```text
def jobFemale() -> str
```

Actual signature for `en_US`:

```text
fake.jobFemale() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.jobFemale()
print(type(value).__name__, value)
```

<a id="faker-jobmale"></a>

## `jobMale`

`jobMale` generates job titles for sample profiles.

Orionis typed contract:

```text
def jobMale() -> str
```

Actual signature for `en_US`:

```text
fake.jobMale() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.jobMale()
print(type(value).__name__, value)
```

<a id="faker-json"></a>

## `json`

Returns JSON text; data_columns controls structure and cls supplies an optional JSON encoder.

Orionis typed contract:

```text
def json(data_columns: list | None=..., num_rows: int=..., indent: int | None=..., cls: type[encoder.JSONEncoder] | None=...) -> str
```

Actual signature for `en_US`:

```text
fake.json(data_columns: List | None = None, num_rows: int = 10, indent: int | None = None, cls: Type[json.encoder.JSONEncoder] | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `data_columns` | Structure, column or generator-token definition. |
| `num_rows` | Number of serialized data rows. |
| `indent` | JSON indentation or None for compact output. |
| `cls` | JSON encoder class. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.json(num_rows=2)
print(type(value).__name__, value)
```

<a id="faker-jsonbytes"></a>

## `jsonBytes`

Generates JSON encoded as bytes rather than str.

Orionis typed contract:

```text
def jsonBytes(data_columns: list | None=..., num_rows: int=..., indent: int | None=..., cls: type[encoder.JSONEncoder] | None=...) -> bytes
```

Actual signature for `en_US`:

```text
fake.jsonBytes(data_columns: List | None = None, num_rows: int = 10, indent: int | None = None, cls: Type[json.encoder.JSONEncoder] | None = None) -> bytes
```

| Parameter | Purpose |
| --- | --- |
| `data_columns` | Structure, column or generator-token definition. |
| `num_rows` | Number of serialized data rows. |
| `indent` | JSON indentation or None for compact output. |
| `cls` | JSON encoder class. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.jsonBytes(num_rows=2)
print(type(value).__name__, value)
```

<a id="faker-kana"></a>

## `kana`

`kana` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def kana() -> str
```

Actual signature for `ja_JP`:

```text
fake.kana() -> str
```

Verified availability: 1 locale. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.kana()
print(type(value).__name__, value)
```

<a id="faker-kananame"></a>

## `kanaName`

`kanaName` generates names and identity components for test profiles.

Orionis typed contract:

```text
def kanaName() -> str
```

Actual signature for `ja_JP`:

```text
fake.kanaName() -> str
```

Verified availability: 1 locale. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.kanaName()
print(type(value).__name__, value)
```

<a id="faker-kananamefemale"></a>

## `kanaNameFemale`

`kanaNameFemale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def kanaNameFemale() -> str
```

Actual signature for `ja_JP`:

```text
fake.kanaNameFemale() -> str
```

Verified availability: 1 locale. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.kanaNameFemale()
print(type(value).__name__, value)
```

<a id="faker-kananamemale"></a>

## `kanaNameMale`

`kanaNameMale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def kanaNameMale() -> str
```

Actual signature for `ja_JP`:

```text
fake.kanaNameMale() -> str
```

Verified availability: 1 locale. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.kanaNameMale()
print(type(value).__name__, value)
```

<a id="faker-kpp"></a>

## `kpp`

`kpp` generates company names and expressions for test entities.

Orionis typed contract:

```text
def kpp() -> str
```

Actual signature for `ru_RU`:

```text
fake.kpp() -> str
```

Verified availability: 1 locale. Example locales: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.kpp()
print(type(value).__name__, value)
```

<a id="faker-kvnr"></a>

## `kvnr`

`kvnr` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def kvnr() -> str
```

Actual signature for `de_DE`:

```text
fake.kvnr() -> str
```

Verified availability: 2 locales. Example locales: `de`, `de_DE`.

```python
fake = SampleFactory(locale="de_DE", seed=7).fake
value = fake.kvnr()
print(type(value).__name__, value)
```

<a id="faker-landaddress"></a>

## `landAddress`

`landAddress` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def landAddress() -> str
```

Actual signature for `ko_KR`:

```text
fake.landAddress() -> str
```

Verified availability: 1 locale. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.landAddress()
print(type(value).__name__, value)
```

<a id="faker-landlinecode"></a>

## `landlineCode`

`landlineCode` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def landlineCode() -> str
```

Actual signature for `de_CH`:

```text
fake.landlineCode() -> str
```

Verified availability: 2 locales. Example locales: `de_CH`, `es_CL`.

```python
fake = SampleFactory(locale="de_CH", seed=7).fake
value = fake.landlineCode()
print(type(value).__name__, value)
```

<a id="faker-landlinenumber"></a>

## `landlineNumber`

`landlineNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def landlineNumber() -> str
```

Actual signature for `az_AZ`:

```text
fake.landlineNumber() -> str
```

Verified availability: 4 locales. Example locales: `az_AZ`, `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.landlineNumber()
print(type(value).__name__, value)
```

<a id="faker-landnumber"></a>

## `landNumber`

`landNumber` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def landNumber() -> str
```

Actual signature for `ko_KR`:

```text
fake.landNumber() -> str
```

Verified availability: 1 locale. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.landNumber()
print(type(value).__name__, value)
```

<a id="faker-languagecode"></a>

## `languageCode`

`languageCode` returns this localized provider's simulated value.

Orionis typed contract:

```text
def languageCode() -> str
```

Actual signature for `en_US`:

```text
fake.languageCode() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.languageCode()
print(type(value).__name__, value)
```

<a id="faker-languagename"></a>

## `languageName`

`languageName` generates names and identity components for test profiles.

Orionis typed contract:

```text
def languageName() -> str
```

Actual signature for `en_US`:

```text
fake.languageName() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.languageName()
print(type(value).__name__, value)
```

<a id="faker-largecompany"></a>

## `largeCompany`

`largeCompany` generates company names and expressions for test entities.

Orionis typed contract:

```text
def largeCompany() -> str
```

Actual signature for `az_AZ`:

```text
fake.largeCompany() -> str
```

Verified availability: 4 locales. Example locales: `az_AZ`, `nl_NL`, `ru_RU`, `tr_TR`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.largeCompany()
print(type(value).__name__, value)
```

<a id="faker-lastkananame"></a>

## `lastKanaName`

`lastKanaName` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastKanaName() -> str
```

Actual signature for `ja_JP`:

```text
fake.lastKanaName() -> str
```

Verified availability: 1 locale. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.lastKanaName()
print(type(value).__name__, value)
```

<a id="faker-lastname"></a>

## `lastName`

`lastName` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastName() -> str
```

Actual signature for `en_US`:

```text
fake.lastName() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.lastName()
print(type(value).__name__, value)
```

<a id="faker-lastnamecommon"></a>

## `lastNameCommon`

`lastNameCommon` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastNameCommon() -> str
```

Actual signature for `bn_BD`:

```text
fake.lastNameCommon() -> str
```

Verified availability: 1 locale. Example locales: `bn_BD`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.lastNameCommon()
print(type(value).__name__, value)
```

<a id="faker-lastnameest"></a>

## `lastNameEst`

`lastNameEst` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastNameEst() -> str
```

Actual signature for `et_EE`:

```text
fake.lastNameEst() -> str
```

Verified availability: 1 locale. Example locales: `et_EE`.

```python
fake = SampleFactory(locale="et_EE", seed=7).fake
value = fake.lastNameEst()
print(type(value).__name__, value)
```

<a id="faker-lastnamefemale"></a>

## `lastNameFemale`

`lastNameFemale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastNameFemale() -> str
```

Actual signature for `en_US`:

```text
fake.lastNameFemale() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.lastNameFemale()
print(type(value).__name__, value)
```

<a id="faker-lastnamefemaleislamic"></a>

## `lastNameFemaleIslamic`

`lastNameFemaleIslamic` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastNameFemaleIslamic() -> str
```

Actual signature for `bn_BD`:

```text
fake.lastNameFemaleIslamic() -> str
```

Verified availability: 1 locale. Example locales: `bn_BD`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.lastNameFemaleIslamic()
print(type(value).__name__, value)
```

<a id="faker-lastnamehinduism"></a>

## `lastNameHinduism`

`lastNameHinduism` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastNameHinduism() -> str
```

Actual signature for `bn_BD`:

```text
fake.lastNameHinduism() -> str
```

Verified availability: 1 locale. Example locales: `bn_BD`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.lastNameHinduism()
print(type(value).__name__, value)
```

<a id="faker-lastnameislamic"></a>

## `lastNameIslamic`

`lastNameIslamic` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastNameIslamic() -> str
```

Actual signature for `bn_BD`:

```text
fake.lastNameIslamic() -> str
```

Verified availability: 1 locale. Example locales: `bn_BD`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.lastNameIslamic()
print(type(value).__name__, value)
```

<a id="faker-lastnamemale"></a>

## `lastNameMale`

`lastNameMale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastNameMale() -> str
```

Actual signature for `en_US`:

```text
fake.lastNameMale() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.lastNameMale()
print(type(value).__name__, value)
```

<a id="faker-lastnamenonbinary"></a>

## `lastNameNonbinary`

`lastNameNonbinary` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastNameNonbinary() -> str
```

Actual signature for `en_US`:

```text
fake.lastNameNonbinary() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.lastNameNonbinary()
print(type(value).__name__, value)
```

<a id="faker-lastnamepair"></a>

## `lastNamePair`

`lastNamePair` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastNamePair() -> tuple[str, str, str]
```

Actual signature for `ja_JP`:

```text
fake.lastNamePair() -> Tuple[str, str, str]
```

Verified availability: 1 locale. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.lastNamePair()
print(type(value).__name__, value)
```

<a id="faker-lastnamerus"></a>

## `lastNameRus`

`lastNameRus` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastNameRus() -> str
```

Actual signature for `et_EE`:

```text
fake.lastNameRus() -> str
```

Verified availability: 1 locale. Example locales: `et_EE`.

```python
fake = SampleFactory(locale="et_EE", seed=7).fake
value = fake.lastNameRus()
print(type(value).__name__, value)
```

<a id="faker-lastnameuniquetofemale"></a>

## `lastNameUniqueToFemale`

`lastNameUniqueToFemale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastNameUniqueToFemale() -> str
```

Actual signature for `az_AZ`:

```text
fake.lastNameUniqueToFemale() -> str
```

Verified availability: 1 locale. Example locales: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.lastNameUniqueToFemale()
print(type(value).__name__, value)
```

<a id="faker-lastnameuniquetomale"></a>

## `lastNameUniqueToMale`

`lastNameUniqueToMale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastNameUniqueToMale() -> str
```

Actual signature for `az_AZ`:

```text
fake.lastNameUniqueToMale() -> str
```

Verified availability: 1 locale. Example locales: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.lastNameUniqueToMale()
print(type(value).__name__, value)
```

<a id="faker-lastnameunisex"></a>

## `lastNameUnisex`

`lastNameUnisex` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastNameUnisex() -> str
```

Actual signature for `az_AZ`:

```text
fake.lastNameUnisex() -> str
```

Verified availability: 1 locale. Example locales: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.lastNameUnisex()
print(type(value).__name__, value)
```

<a id="faker-lastromanizedname"></a>

## `lastRomanizedName`

`lastRomanizedName` generates names and identity components for test profiles.

Orionis typed contract:

```text
def lastRomanizedName() -> str
```

Actual signature for `ja_JP`:

```text
fake.lastRomanizedName() -> str
```

Verified availability: 3 locales. Example locales: `ja_JP`, `zh_CN`, `zh_TW`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.lastRomanizedName()
print(type(value).__name__, value)
```

<a id="faker-latitude"></a>

## `latitude`

`latitude` generates coordinates and locations for geographic fixtures.

Orionis typed contract:

```text
def latitude() -> Decimal
```

Actual signature for `en_US`:

```text
fake.latitude() -> decimal.Decimal
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.latitude()
print(type(value).__name__, value)
```

<a id="faker-latlng"></a>

## `latlng`

`latlng` generates coordinates and locations for geographic fixtures.

Orionis typed contract:

```text
def latlng() -> tuple[Decimal, Decimal]
```

Actual signature for `en_US`:

```text
fake.latlng() -> Tuple[decimal.Decimal, decimal.Decimal]
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.latlng()
print(type(value).__name__, value)
```

<a id="faker-legalpersonnit"></a>

## `legalPersonNit`

`legalPersonNit` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def legalPersonNit() -> str
```

Actual signature for `es_CO`:

```text
fake.legalPersonNit() -> str
```

Verified availability: 1 locale. Example locales: `es_CO`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.legalPersonNit()
print(type(value).__name__, value)
```

<a id="faker-legalpersonnitwithcheckdigit"></a>

## `legalPersonNitWithCheckDigit`

`legalPersonNitWithCheckDigit` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def legalPersonNitWithCheckDigit() -> str
```

Actual signature for `es_CO`:

```text
fake.legalPersonNitWithCheckDigit() -> str
```

Verified availability: 1 locale. Example locales: `es_CO`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.legalPersonNitWithCheckDigit()
print(type(value).__name__, value)
```

<a id="faker-lexify"></a>

## `lexify`

Replaces `?` placeholders with characters from `letters`.

Orionis typed contract:

```text
def lexify(text: str=..., letters: str=...) -> str
```

Actual signature for `en_US`:

```text
fake.lexify(text: str = '????', letters: str = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ') -> str
```

| Parameter | Purpose |
| --- | --- |
| `text` | Template or text processed by the provider. |
| `letters` | Alphabetic character population. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.lexify()
print(type(value).__name__, value)
```

<a id="faker-licenseplate"></a>

## `licensePlate`

`licensePlate` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlate() -> str
```

Actual signature for `en_US`:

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

| Parameter | Purpose |
| --- | --- |
| `ar` | Selects the Arabic plate representation in the locale exposing this option. |
| `region_name` | Region name used to form the local license plate. |
| `temporary_plate` | Requests a temporary plate where the locale supports it. |

Actual locale variants:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ` and 102 more:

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

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.licensePlate()
print(type(value).__name__, value)
```

<a id="faker-licenseplatear"></a>

## `licensePlateAr`

`licensePlateAr` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateAr() -> str
```

Actual signature for `ar_SA`:

```text
fake.licensePlateAr() -> str
```

Verified availability: 1 locale. Example locales: `ar_SA`.

```python
fake = SampleFactory(locale="ar_SA", seed=7).fake
value = fake.licensePlateAr()
print(type(value).__name__, value)
```

<a id="faker-licenseplatebyprovince"></a>

## `licensePlateByProvince`

`licensePlateByProvince` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateByProvince(province_prefix: str | None=...) -> str
```

Actual signature for `es_ES`:

```text
fake.licensePlateByProvince(province_prefix: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `province_prefix` | Locale-supported province prefix. |

Verified availability: 2 locales. Example locales: `es_ES`, `es`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.licensePlateByProvince()
print(type(value).__name__, value)
```

<a id="faker-licenseplatebystate"></a>

## `licensePlateByState`

`licensePlateByState` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateByState(state_abbr: str | None=...) -> str
```

Actual signature for `es_MX`:

```text
fake.licensePlateByState(state_abbr: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `state_abbr` | State abbreviation restricting localized output. |

Verified availability: 1 locale. Example locales: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.licensePlateByState()
print(type(value).__name__, value)
```

<a id="faker-licenseplatecar"></a>

## `licensePlateCar`

`licensePlateCar` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateCar() -> str
```

Actual signature for `nl_NL`:

```text
fake.licensePlateCar() -> str
```

Verified availability: 1 locale. Example locales: `nl_NL`.

```python
fake = SampleFactory(locale="nl_NL", seed=7).fake
value = fake.licensePlateCar()
print(type(value).__name__, value)
```

<a id="faker-licenseplatecdmx"></a>

## `licensePlateCdmx`

`licensePlateCdmx` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateCdmx() -> str
```

Actual signature for `es_MX`:

```text
fake.licensePlateCdmx() -> str
```

Verified availability: 1 locale. Example locales: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.licensePlateCdmx()
print(type(value).__name__, value)
```

<a id="faker-licenseplatediplomatic"></a>

## `licensePlateDiplomatic`

`licensePlateDiplomatic` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateDiplomatic() -> str
```

Actual signature for `es_CL`:

```text
fake.licensePlateDiplomatic() -> str
```

Verified availability: 1 locale. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.licensePlateDiplomatic()
print(type(value).__name__, value)
```

<a id="faker-licenseplateen"></a>

## `licensePlateEn`

`licensePlateEn` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateEn() -> str
```

Actual signature for `ar_SA`:

```text
fake.licensePlateEn() -> str
```

Verified availability: 1 locale. Example locales: `ar_SA`.

```python
fake = SampleFactory(locale="ar_SA", seed=7).fake
value = fake.licensePlateEn()
print(type(value).__name__, value)
```

<a id="faker-licenseplatemercosur"></a>

## `licensePlateMercosur`

`licensePlateMercosur` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateMercosur() -> str
```

Actual signature for `es_AR`:

```text
fake.licensePlateMercosur() -> str
```

Verified availability: 1 locale. Example locales: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.licensePlateMercosur()
print(type(value).__name__, value)
```

<a id="faker-licenseplatemotorbike"></a>

## `licensePlateMotorbike`

`licensePlateMotorbike` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateMotorbike() -> str
```

Actual signature for `nl_NL`:

```text
fake.licensePlateMotorbike() -> str
```

Verified availability: 1 locale. Example locales: `nl_NL`.

```python
fake = SampleFactory(locale="nl_NL", seed=7).fake
value = fake.licensePlateMotorbike()
print(type(value).__name__, value)
```

<a id="faker-licenseplatenew"></a>

## `licensePlateNew`

`licensePlateNew` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateNew() -> str
```

Actual signature for `es_CL`:

```text
fake.licensePlateNew() -> str
```

Verified availability: 1 locale. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.licensePlateNew()
print(type(value).__name__, value)
```

<a id="faker-licenseplateold"></a>

## `licensePlateOld`

`licensePlateOld` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateOld() -> str
```

Actual signature for `es_AR`:

```text
fake.licensePlateOld() -> str
```

Verified availability: 3 locales. Example locales: `es_AR`, `es_CL`, `es_MX`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.licensePlateOld()
print(type(value).__name__, value)
```

<a id="faker-licenseplatepolice"></a>

## `licensePlatePolice`

`licensePlatePolice` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlatePolice() -> str
```

Actual signature for `es_CL`:

```text
fake.licensePlatePolice() -> str
```

Verified availability: 1 locale. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.licensePlatePolice()
print(type(value).__name__, value)
```

<a id="faker-licenseplateregexformats"></a>

## `licensePlateRegexFormats`

`licensePlateRegexFormats` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateRegexFormats() -> list[str]
```

Actual signature for `pl_PL`:

```text
fake.licensePlateRegexFormats() -> List[str]
```

Verified availability: 1 locale. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.licensePlateRegexFormats()
print(type(value).__name__, value)
```

<a id="faker-licenseplatestate"></a>

## `licensePlateState`

`licensePlateState` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateState() -> str
```

Actual signature for `es_MX`:

```text
fake.licensePlateState() -> str
```

Verified availability: 1 locale. Example locales: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.licensePlateState()
print(type(value).__name__, value)
```

<a id="faker-licenseplatestateabbr"></a>

## `licensePlateStateAbbr`

`licensePlateStateAbbr` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateStateAbbr() -> str
```

Actual signature for `es_MX`:

```text
fake.licensePlateStateAbbr() -> str
```

Verified availability: 1 locale. Example locales: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.licensePlateStateAbbr()
print(type(value).__name__, value)
```

<a id="faker-licenseplatetemporary"></a>

## `licensePlateTemporary`

`licensePlateTemporary` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateTemporary() -> str
```

Actual signature for `es_CL`:

```text
fake.licensePlateTemporary() -> str
```

Verified availability: 1 locale. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.licensePlateTemporary()
print(type(value).__name__, value)
```

<a id="faker-licenseplateunified"></a>

## `licensePlateUnified`

`licensePlateUnified` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def licensePlateUnified() -> str
```

Actual signature for `es_ES`:

```text
fake.licensePlateUnified() -> str
```

Verified availability: 3 locales. Example locales: `es_ES`, `es`, `es_MX`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.licensePlateUnified()
print(type(value).__name__, value)
```

<a id="faker-lineaddress"></a>

## `lineAddress`

`lineAddress` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def lineAddress() -> str
```

Actual signature for `el_GR`:

```text
fake.lineAddress() -> str
```

Verified availability: 1 locale. Example locales: `el_GR`.

```python
fake = SampleFactory(locale="el_GR", seed=7).fake
value = fake.lineAddress()
print(type(value).__name__, value)
```

<a id="faker-linuxplatformtoken"></a>

## `linuxPlatformToken`

`linuxPlatformToken` generates User-Agent strings and components for simulated clients.

Orionis typed contract:

```text
def linuxPlatformToken() -> str
```

Actual signature for `en_US`:

```text
fake.linuxPlatformToken() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.linuxPlatformToken()
print(type(value).__name__, value)
```

<a id="faker-linuxprocessor"></a>

## `linuxProcessor`

`linuxProcessor` generates User-Agent strings and components for simulated clients.

Orionis typed contract:

```text
def linuxProcessor() -> str
```

Actual signature for `en_US`:

```text
fake.linuxProcessor() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.linuxProcessor()
print(type(value).__name__, value)
```

<a id="faker-locale"></a>

## `locale`

`locale` returns this localized provider's simulated value.

Orionis typed contract:

```text
def locale() -> str
```

Actual signature for `en_US`:

```text
fake.locale() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.locale()
print(type(value).__name__, value)
```

<a id="faker-localizedean"></a>

## `localizedEan`

`localizedEan` generates product codes and check digits for test catalogs.

Orionis typed contract:

```text
def localizedEan(length: int=...) -> str
```

Actual signature for `en_US`:

```text
fake.localizedEan(length: int = 13) -> str
```

| Parameter | Purpose |
| --- | --- |
| `length` | Value length/size; units depend on this provider. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.localizedEan()
print(type(value).__name__, value)
```

<a id="faker-localizedean13"></a>

## `localizedEan13`

`localizedEan13` generates product codes and check digits for test catalogs.

Orionis typed contract:

```text
def localizedEan13() -> str
```

Actual signature for `en_US`:

```text
fake.localizedEan13() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.localizedEan13()
print(type(value).__name__, value)
```

<a id="faker-localizedean8"></a>

## `localizedEan8`

`localizedEan8` generates product codes and check digits for test catalogs.

Orionis typed contract:

```text
def localizedEan8() -> str
```

Actual signature for `en_US`:

```text
fake.localizedEan8() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.localizedEan8()
print(type(value).__name__, value)
```

<a id="faker-locallatitude"></a>

## `localLatitude`

`localLatitude` generates coordinates and locations for geographic fixtures.

Orionis typed contract:

```text
def localLatitude() -> Decimal
```

Actual signature for `de_AT`:

```text
fake.localLatitude() -> decimal.Decimal
```

Verified availability: 3 locales. Example locales: `de_AT`, `el_GR`, `mk_MK`.

```python
fake = SampleFactory(locale="de_AT", seed=7).fake
value = fake.localLatitude()
print(type(value).__name__, value)
```

<a id="faker-locallatlng"></a>

## `localLatlng`

`localLatlng` generates coordinates and locations for geographic fixtures.

Orionis typed contract:

```text
def localLatlng(country_code: str=..., coords_only: bool=...) -> tuple[str, ...] | None
```

Actual signature for `en_US`:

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

| Parameter | Purpose |
| --- | --- |
| `country_code` | Country code for localized selection. |
| `coords_only` | Returns coordinates only, without location metadata. |

Actual locale variants:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ` and 102 more:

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

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.localLatlng()
print(type(value).__name__, value)
```

<a id="faker-locallongitude"></a>

## `localLongitude`

`localLongitude` generates coordinates and locations for geographic fixtures.

Orionis typed contract:

```text
def localLongitude() -> Decimal
```

Actual signature for `de_AT`:

```text
fake.localLongitude() -> decimal.Decimal
```

Verified availability: 3 locales. Example locales: `de_AT`, `el_GR`, `mk_MK`.

```python
fake = SampleFactory(locale="de_AT", seed=7).fake
value = fake.localLongitude()
print(type(value).__name__, value)
```

<a id="faker-localregon"></a>

## `localRegon`

`localRegon` generates company names and expressions for test entities.

Orionis typed contract:

```text
def localRegon() -> str
```

Actual signature for `pl_PL`:

```text
fake.localRegon() -> str
```

Verified availability: 1 locale. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.localRegon()
print(type(value).__name__, value)
```

<a id="faker-locationonland"></a>

## `locationOnLand`

`locationOnLand` generates coordinates and locations for geographic fixtures.

Orionis typed contract:

```text
def locationOnLand(coords_only: bool=...) -> tuple[str, ...]
```

Actual signature for `en_US`:

```text
fake.locationOnLand(coords_only: bool = False) -> Tuple[str, ...]
```

| Parameter | Purpose |
| --- | --- |
| `coords_only` | Returns coordinates only, without location metadata. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.locationOnLand()
print(type(value).__name__, value)
```

<a id="faker-longitude"></a>

## `longitude`

`longitude` generates coordinates and locations for geographic fixtures.

Orionis typed contract:

```text
def longitude() -> Decimal
```

Actual signature for `en_US`:

```text
fake.longitude() -> decimal.Decimal
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.longitude()
print(type(value).__name__, value)
```

<a id="faker-luzonprovince"></a>

## `luzonProvince`

`luzonProvince` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def luzonProvince() -> str
```

Actual signature for `en_PH`:

```text
fake.luzonProvince() -> str
```

Verified availability: 3 locales. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.luzonProvince()
print(type(value).__name__, value)
```

<a id="faker-luzonprovinceaddress"></a>

## `luzonProvinceAddress`

`luzonProvinceAddress` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def luzonProvinceAddress() -> str
```

Actual signature for `en_PH`:

```text
fake.luzonProvinceAddress() -> str
```

Verified availability: 3 locales. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.luzonProvinceAddress()
print(type(value).__name__, value)
```

<a id="faker-luzonprovincepostcode"></a>

## `luzonProvincePostcode`

`luzonProvincePostcode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def luzonProvincePostcode() -> str
```

Actual signature for `en_PH`:

```text
fake.luzonProvincePostcode() -> str
```

Verified availability: 3 locales. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.luzonProvincePostcode()
print(type(value).__name__, value)
```

## Preparing examples

**Optional CLI runner.** Copy this module only to execute literal catalog entries without adapting them; its model is test metadata, not an application requirement.

Use the [current Faker application](/en/faker#faker-demo) and preserve its installed backend and lockfile. The 40.69.0 catalog is a versioned reference, not an instruction to replace your dependency. A locale is a language/country selection such as `en_US` or `es_CO`, not an application timezone.

Save this **complete native command** as `app/console/commands/docs_faker_reference_command.py` at the project root. Its model is only factory metadata: no new table, connection, migration or HTTP route is needed. Accessing `factory.fake` does not call `definition()` or persist a model.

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

Run it from that root:

```shell
uv run orionis docs:faker-reference
```

The output begins with `str`, followed by a generated word. To run an entry below, replace **only the three example statements inside `handle()`** (`fake`, `value` and `print`), keeping their indentation with that entry's full Python block; retain the imports, model and factory. Run the same command again. Each entry selects a verified compatible locale and seed and prints its result type and value. The image example prints the byte count instead of binary contents. Different entries are independent; they do not require previous snippets to have run.

Each catalog entry includes the additional datetime imports it needs. Copy those imports into the module import group; inside `handle()`, replace only the three sample statements with the entry's executable statements, retaining their indentation. The template does not import unused datetime names.

Temporal examples that accept `tzinfo` pass `UTC` explicitly so the example declares its temporal policy explicitly. In a booted application, omitting that argument uses Orionis's application timezone for native temporal providers; `tzinfo=None` explicitly requests the backend's naive/native behavior. A seed does not freeze the clock: relative date ranges and current-date providers can change on another day.

Each entry preserves the Orionis typed contract and shows concrete runtime defaults for a selected locale, followed by other signature variants where necessary. **`...` in a typed declaration means that the stub leaves the default unspecified**; it is not an argument to pass. Method names are camelCase, while keyword arguments retain the native provider's names. A method absent from a selected locale raises `AttributeError`; constructor fallback for an unsupported locale does not add a missing provider.

Types `T` and `TEnum` preserve supplied value/Enum types. `Callable`, `Iterable`, `Sequence`, `Collection`, `Any`, `Decimal`, `UUID` and `datetime` describe Python results, not automatic ORM casts or JSON encoding. Convert/encode values deliberately when building responses. A generated filename, URL or address is data: it does not create a file or open a network connection.

Providers propagate their parameter and formatting errors. Image generation optionally needs Pillow, and XML generation optionally needs xmltodict; install them only when using those providers. The [usage guide](/en/faker) explains unique/optional views, extension and safe development use. Uniqueness is instance-local and needs hashable call arguments. The backend recursively converts dict/list/set results for comparison, while other nested unhashable shapes can still fail. It does not replace a database constraint. These examples do not establish that every provider exists in every locale or that generated identifiers belong to no real person.
