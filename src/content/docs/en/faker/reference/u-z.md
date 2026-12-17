---
title: "Faker: providers U–Z"
description: "Signatures, parameters, locales and examples for providers U-Z."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


This page covers **43 names** in the U-Z range. The complete catalog includes **675 typed provider methods (694 signatures including overloads)**, **7 backend helpers** and **6 additional runtime providers**. The typed declarations belong to Orionis **1.16.0** and were derived from Faker 40.43.0. The concrete signatures and locale availability below were rechecked with **Faker 40.69.0 across its 111 locales**. The backend can evolve independently of Orionis, so these runtime details are a versioned snapshot, not a guarantee about every dependency version.

In an existing factory, use `self.fake`; in a service, use an owned `Fake` generator as in the [current project’s preview](/en/faker#generate-data-from-the-current-service-and-controller). Each entry uses `SampleFactory` only as a verification-fixture alias. Retain the entry’s explicit locale and choose providers available in the installed backend. Using Faker in the application requires no new model, migration or dependency version.

## Catalog index

[A-D](/en/faker/reference/a-d) · [E-H](/en/faker/reference/e-h) · [I-L](/en/faker/reference/i-l) · [M-P](/en/faker/reference/m-p) · [Q-T](/en/faker/reference/q-t) · [U-Z](/en/faker/reference/u-z)

<a id="faker-uid"></a>

## `uid`


Generate a fictional Swiss nine-digit enterprise identifier (UID/IDE) in the selected locale's format.

Orionis typed contract:

```text
def uid() -> str
```

Actual signature for `fr_CH` (Faker 40.69.0):

```text
fake.uid() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `fr_CH`.

```python
fake = SampleFactory(locale="fr_CH", seed=7).fake
value = fake.uid()
print(type(value).__name__, value)
```

<a id="faker-umid"></a>

## `umid`

`umid` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def umid() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.umid() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.umid()
print(type(value).__name__, value)
```

<a id="faker-unionterritory"></a>

## `unionTerritory`

`unionTerritory` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def unionTerritory() -> str
```

Actual signature for `en_IN` (Faker 40.69.0):

```text
fake.unionTerritory() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.unionTerritory()
print(type(value).__name__, value)
```

<a id="faker-unixdevice"></a>

## `unixDevice`

`unixDevice` generates fictional filenames, paths and media types; it does not create files on disk.

Orionis typed contract:

```text
def unixDevice(prefix: str | None=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.unixDevice(prefix: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `prefix` | Generated string prefix. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.unixDevice()
print(type(value).__name__, value)
```

<a id="faker-unixpartition"></a>

## `unixPartition`

`unixPartition` generates fictional filenames, paths and media types; it does not create files on disk.

Orionis typed contract:

```text
def unixPartition(prefix: str | None=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.unixPartition(prefix: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `prefix` | Generated string prefix. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.unixPartition()
print(type(value).__name__, value)
```

<a id="faker-unixtime"></a>

## `unixTime`


Generate integer Unix epoch seconds between the selected endpoints. This is a numeric timestamp, not a formatted date string.

Orionis typed contract:

```text
def unixTime(end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=..., start_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> float
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.unixTime(end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, start_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> float
```

| Parameter | Purpose |
| --- | --- |
| `end_datetime` | Ending datetime interval boundary. |
| `start_datetime` | Starting datetime interval boundary. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.unixTime()
print(type(value).__name__, value)
```

<a id="faker-upca"></a>

## `upcA`

`upcA` generates product codes and check digits for test catalogs.

Orionis typed contract:

```text
def upcA(upc_ae_mode: bool=..., base: str | None=..., number_system_digit: int | None=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.upcA(upc_ae_mode: bool = False, base: str | None = None, number_system_digit: int | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `upc_ae_mode` | Generates UPC-A with a UPC-E equivalent, enabling base and number_system_digit. |
| `base` | Six-digit base for UPC-A/UPC-E conversion; unsupported values may generate another base. |
| `number_system_digit` | UPC number-system digit: 0 or 1. |

Verified availability: 108 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`, `ar_EG`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.upcA()
print(type(value).__name__, value)
```

<a id="faker-upce"></a>

## `upcE`

`upcE` generates product codes and check digits for test catalogs.

Orionis typed contract:

```text
def upcE(base: str | None=..., number_system_digit: int | None=..., safe_mode: bool=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.upcE(base: str | None = None, number_system_digit: int | None = None, safe_mode: bool = True) -> str
```

| Parameter | Purpose |
| --- | --- |
| `base` | Six-digit base for UPC-A/UPC-E conversion; unsupported values may generate another base. |
| `number_system_digit` | UPC number-system digit: 0 or 1. |
| `safe_mode` | Requires reversible UPC-E to UPC-A conversion and back. |

Verified availability: 108 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`, `ar_EG`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.upcE()
print(type(value).__name__, value)
```

<a id="faker-uri"></a>

## `uri`

`uri` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def uri(schemes: list[str] | None=..., deep: int | None=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.uri(schemes: List[str] | None = None, deep: int | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `schemes` | Permitted URL schemes. |
| `deep` | URI path segment depth. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.uri()
print(type(value).__name__, value)
```

<a id="faker-uriextension"></a>

## `uriExtension`

`uriExtension` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def uriExtension() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.uriExtension() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.uriExtension()
print(type(value).__name__, value)
```

<a id="faker-uripage"></a>

## `uriPage`

`uriPage` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def uriPage() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.uriPage() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.uriPage()
print(type(value).__name__, value)
```

<a id="faker-uripath"></a>

## `uriPath`

`uriPath` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def uriPath(deep: int | None=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.uriPath(deep: int | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `deep` | URI path segment depth. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.uriPath()
print(type(value).__name__, value)
```

<a id="faker-url"></a>

## `url`

`url` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def url(schemes: list[str] | None=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.url(schemes: List[str] | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `schemes` | Permitted URL schemes. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.url()
print(type(value).__name__, value)
```

<a id="faker-useragent"></a>

## `userAgent`

`userAgent` generates User-Agent strings and components for simulated clients.

Orionis typed contract:

```text
def userAgent() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.userAgent() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.userAgent()
print(type(value).__name__, value)
```

<a id="faker-username"></a>

## `userName`

`userName` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def userName() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.userName() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.userName()
print(type(value).__name__, value)
```

<a id="faker-uuid1"></a>

## `uuid1`


Generate a UUID version 1 and apply `cast_to` (text by default). In Faker 40.69.0 its timestamp, node and clock sequence come from the seeded generator; its time field is fictional rather than the current clock.

Orionis typed contract:

```text
def uuid1() -> str
def uuid1(cast_to: None) -> UUID
def uuid1(cast_to: Callable[[UUID], str]) -> str
def uuid1(cast_to: Callable[[UUID], bytes]) -> bytes
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.uuid1(cast_to: Callable[[uuid.UUID], str] | Callable[[uuid.UUID], bytes] | None = <class 'str'>) -> bytes | str | uuid.UUID
```

| Parameter | Purpose |
| --- | --- |
| `cast_to` | Final UUID representation type, such as str or UUID. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.uuid1()
print(type(value).__name__, value)
```

<a id="faker-uuid4"></a>

## `uuid4`


Generate a UUID version 4 and apply `cast_to` (text by default). Pass `cast_to=None` to retain a UUID object. Faker's seeded RNG is for fixtures, not production security tokens.

Orionis typed contract:

```text
def uuid4() -> str
def uuid4(cast_to: None) -> UUID
def uuid4(cast_to: Callable[[UUID], str]) -> str
def uuid4(cast_to: Callable[[UUID], bytes]) -> bytes
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.uuid4(cast_to: Callable[[uuid.UUID], str] | Callable[[uuid.UUID], bytes] | None = <class 'str'>) -> bytes | str | uuid.UUID
```

| Parameter | Purpose |
| --- | --- |
| `cast_to` | Final UUID representation type, such as str or UUID. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.uuid4()
print(type(value).__name__, value)
```

<a id="faker-uuid7"></a>

## `uuid7`


Generate the UUID version 7 layout and apply `cast_to` (text by default). Faker 40.69.0 draws its timestamp and random bits from the seeded generator: consecutive calls are not guaranteed to be chronologically increasing.

Orionis typed contract:

```text
def uuid7() -> str
def uuid7(cast_to: None) -> UUID
def uuid7(cast_to: Callable[[UUID], str]) -> str
def uuid7(cast_to: Callable[[UUID], bytes]) -> bytes
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.uuid7(cast_to: Callable[[uuid.UUID], str] | Callable[[uuid.UUID], bytes] | None = <class 'str'>) -> bytes | str | uuid.UUID
```

| Parameter | Purpose |
| --- | --- |
| `cast_to` | Final UUID representation type, such as str or UUID. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.uuid7()
print(type(value).__name__, value)
```

<a id="faker-vatid"></a>

## `vatId`

`vatId` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def vatId() -> str
```

Actual signature for `es_ES` (Faker 40.69.0):

```text
fake.vatId() -> str
```

Actual locale variants:

`es_ES`, `bg_BG`, `cs_CZ`, `de`, `de_AT`, `de_CH` and 30 more:

```text
fake.vatId() -> str
```

`el_GR`:

```text
fake.vatId(prefix: bool = True) -> str
```

| Parameter | Purpose |
| --- | --- |
| `prefix` | Generated string prefix. |

Verified availability: 37 locales in Faker 40.69.0. Example locales: `es_ES`, `bg_BG`, `cs_CZ`, `de`, `de_AT`, `de_CH`, `de_DE`, `dk_DK`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.vatId()
print(type(value).__name__, value)
```

<a id="faker-vehiclecategory"></a>

## `vehicleCategory`

`vehicleCategory` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def vehicleCategory() -> str
```

Actual signature for `ru_RU` (Faker 40.69.0):

```text
fake.vehicleCategory() -> str
```

Verified availability: 2 locales in Faker 40.69.0. Example locales: `ru_RU`, `uk_UA`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.vehicleCategory()
print(type(value).__name__, value)
```

<a id="faker-vehiclecategoryletter"></a>

## `vehicleCategoryLetter`

`vehicleCategoryLetter` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def vehicleCategoryLetter() -> str
```

Actual signature for `bn_BD` (Faker 40.69.0):

```text
fake.vehicleCategoryLetter() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `bn_BD`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.vehicleCategoryLetter()
print(type(value).__name__, value)
```

<a id="faker-vehiclecategorynumber"></a>

## `vehicleCategoryNumber`

`vehicleCategoryNumber` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def vehicleCategoryNumber() -> str
```

Actual signature for `bn_BD` (Faker 40.69.0):

```text
fake.vehicleCategoryNumber() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `bn_BD`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.vehicleCategoryNumber()
print(type(value).__name__, value)
```

<a id="faker-vehicleserialnumber"></a>

## `vehicleSerialNumber`

`vehicleSerialNumber` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def vehicleSerialNumber() -> str
```

Actual signature for `bn_BD` (Faker 40.69.0):

```text
fake.vehicleSerialNumber() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `bn_BD`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.vehicleSerialNumber()
print(type(value).__name__, value)
```

<a id="faker-vibuildingnumberformat"></a>

## `viBuildingNumberFormat`

`viBuildingNumberFormat` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def viBuildingNumberFormat() -> str
```

Actual signature for `vi_VN` (Faker 40.69.0):

```text
fake.viBuildingNumberFormat() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.viBuildingNumberFormat()
print(type(value).__name__, value)
```

<a id="faker-village"></a>

## `village`

`village` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def village() -> str
```

Actual signature for `az_AZ` (Faker 40.69.0):

```text
fake.village() -> str
```

Verified availability: 2 locales in Faker 40.69.0. Example locales: `az_AZ`, `hy_AM`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.village()
print(type(value).__name__, value)
```

<a id="faker-villageprefix"></a>

## `villagePrefix`

`villagePrefix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def villagePrefix() -> str
```

Actual signature for `hy_AM` (Faker 40.69.0):

```text
fake.villagePrefix() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `hy_AM`.

```python
fake = SampleFactory(locale="hy_AM", seed=7).fake
value = fake.villagePrefix()
print(type(value).__name__, value)
```

<a id="faker-villagesuffix"></a>

## `villageSuffix`

`villageSuffix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def villageSuffix() -> str
```

Actual signature for `az_AZ` (Faker 40.69.0):

```text
fake.villageSuffix() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.villageSuffix()
print(type(value).__name__, value)
```

<a id="faker-vin"></a>

## `vin`

`vin` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def vin() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.vin() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.vin()
print(type(value).__name__, value)
```

<a id="faker-visayasprovince"></a>

## `visayasProvince`

`visayasProvince` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def visayasProvince() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.visayasProvince() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.visayasProvince()
print(type(value).__name__, value)
```

<a id="faker-visayasprovinceaddress"></a>

## `visayasProvinceAddress`

`visayasProvinceAddress` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def visayasProvinceAddress() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.visayasProvinceAddress() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.visayasProvinceAddress()
print(type(value).__name__, value)
```

<a id="faker-visayasprovincepostcode"></a>

## `visayasProvincePostcode`

`visayasProvincePostcode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def visayasProvincePostcode() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.visayasProvincePostcode() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.visayasProvincePostcode()
print(type(value).__name__, value)
```

<a id="faker-wilaya"></a>

## `wilaya`

`wilaya` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def wilaya() -> str
```

Actual signature for `ar_DZ` (Faker 40.69.0):

```text
fake.wilaya() -> str
```

Verified availability: 2 locales in Faker 40.69.0. Example locales: `ar_DZ`, `fr_DZ`.

```python
fake = SampleFactory(locale="ar_DZ", seed=7).fake
value = fake.wilaya()
print(type(value).__name__, value)
```

<a id="faker-windowsplatformtoken"></a>

## `windowsPlatformToken`

`windowsPlatformToken` generates User-Agent strings and components for simulated clients.

Orionis typed contract:

```text
def windowsPlatformToken() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.windowsPlatformToken() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.windowsPlatformToken()
print(type(value).__name__, value)
```

<a id="faker-word"></a>

## `word`

`word` generates placeholder text for content and forms.

Orionis typed contract:

```text
def word(part_of_speech: str | None=..., ext_word_list: Sequence[str] | None=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.word(part_of_speech: str | None = None, ext_word_list: Sequence[str] | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `part_of_speech` | Vocabulary grammatical category where supported by the locale. |
| `ext_word_list` | Alternative vocabulary or None for native data. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.word()
print(type(value).__name__, value)
```

<a id="faker-words"></a>

## `words`

`words` generates placeholder text for content and forms.

Orionis typed contract:

```text
def words(nb: int=..., ext_word_list: list[str] | None=..., part_of_speech: str | None=..., unique: bool=...) -> list[str]
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.words(nb: int = 3, ext_word_list: List[str] | None = None, part_of_speech: str | None = None, unique: bool = False) -> List[str]
```

| Parameter | Purpose |
| --- | --- |
| `nb` | Requested result count. |
| `ext_word_list` | Alternative vocabulary or None for native data. |
| `part_of_speech` | Vocabulary grammatical category where supported by the locale. |
| `unique` | Requests nonrepeating selections within this call. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.words()
print(type(value).__name__, value)
```

<a id="faker-xml"></a>

## `xml`

Generates XML text and requires xmltodict. Without that dependency it raises faker.exceptions.UnsupportedFeature. Use nb_elements and permitted types to control structure.

Orionis typed contract:

```text
def xml(nb_elements: int=..., variable_nb_elements: bool=..., value_types: list[type] | tuple[type, ...] | None=..., allowed_types: list[type] | tuple[type, ...] | None=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.xml(nb_elements: int = 10, variable_nb_elements: bool = True, value_types: List[Type] | Tuple[Type, ...] | None = None, allowed_types: List[Type] | Tuple[Type, ...] | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `nb_elements` | Number of elements to generate. |
| `variable_nb_elements` | Allows count variation around its target. |
| `value_types` | Python types of generated values. |
| `allowed_types` | Python types the container may select. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

The example handles a missing dependency; install `Pillow` for images or `xmltodict` for XML in the environment using that provider.

```python
from faker.exceptions import UnsupportedFeature

fake = SampleFactory(locale="en_US", seed=7).fake
try:
    value = fake.xml(nb_elements=2)
except UnsupportedFeature:
    value = None
print(type(value).__name__, value)
```


To generate XML instead of taking the handled fallback, install the optional backend dependency with `uv add xmltodict` and rerun this script. Orionis does not require it for other Faker providers.

<a id="faker-year"></a>

## `year`

`year` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def year() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.year() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.year()
print(type(value).__name__, value)
```

<a id="faker-zip"></a>

## `zip`

Generates ZIP archive bytes in memory. Does not write a file; num_files, min_file_size and uncompressed_size must be positive and compatible.

Orionis typed contract:

```text
def zip(uncompressed_size: int=..., num_files: int=..., min_file_size: int=..., compression: str | None=...) -> bytes
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.zip(uncompressed_size: int = 65536, num_files: int = 1, min_file_size: int = 4096, compression: str | None = None) -> bytes
```

| Parameter | Purpose |
| --- | --- |
| `uncompressed_size` | Total uncompressed size in bytes. |
| `num_files` | Number of files in the archive. |
| `min_file_size` | Minimum bytes per file. |
| `compression` | Native compression algorithm or None. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.zip(uncompressed_size=128, min_file_size=64, num_files=1)
print(type(value).__name__, len(value))
```

<a id="faker-zipcode"></a>

## `zipcode`

`zipcode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def zipcode() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.zipcode() -> str
```

Verified availability: 48 locales in Faker 40.69.0. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.zipcode()
print(type(value).__name__, value)
```

<a id="faker-zipcodeinarmy"></a>

## `zipcodeInArmy`

`zipcodeInArmy` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def zipcodeInArmy() -> int
```

Actual signature for `en_IN` (Faker 40.69.0):

```text
fake.zipcodeInArmy() -> int
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.zipcodeInArmy()
print(type(value).__name__, value)
```

<a id="faker-zipcodeinmilitary"></a>

## `zipcodeInMilitary`

`zipcodeInMilitary` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def zipcodeInMilitary() -> int
```

Actual signature for `en_IN` (Faker 40.69.0):

```text
fake.zipcodeInMilitary() -> int
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.zipcodeInMilitary()
print(type(value).__name__, value)
```

<a id="faker-zipcodeinstate"></a>

## `zipcodeInState`

`zipcodeInState` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def zipcodeInState(state_abbr: str | None=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.zipcodeInState(state_abbr: str | None = None) -> str
```

Actual locale variants:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG` and 40 more:

```text
fake.zipcodeInState(state_abbr: str | None = None) -> str
```

`en_IN`:

```text
fake.zipcodeInState(state_abbr: str | None = None, include_union_territories: bool = False) -> int
```

| Parameter | Purpose |
| --- | --- |
| `state_abbr` | State abbreviation restricting localized output. |
| `include_union_territories` | Includes Indian Union Territories in postal codes. |

Verified availability: 47 locales in Faker 40.69.0. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.zipcodeInState()
print(type(value).__name__, value)
```

<a id="faker-zipcodeplus4"></a>

## `zipcodePlus4`

`zipcodePlus4` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def zipcodePlus4() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.zipcodePlus4() -> str
```

Verified availability: 46 locales in Faker 40.69.0. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.zipcodePlus4()
print(type(value).__name__, value)
```

## Preparing examples

**Optional CLI runner.** Copy this module only to execute literal catalog entries without adapting them; its model is test metadata, not an application requirement.

Use the [Faker project setup](/en/faker#faker-demo), then save this complete module as `app/console/commands/docs_faker_reference_command.py` in that project's root. It runs in the current application command runtime without a new database, migration or existing `ProductFactory`. The model is only the factory's required metadata; none of these snippets calls `make()` or `create()`.

Each catalog entry includes the additional datetime imports it needs. Copy those imports into the module import group; inside `handle()`, replace only the three sample statements with the entry's executable statements, retaining their indentation. The template does not import unused datetime names.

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

Run it from the project root:

```shell
uv run orionis docs:faker-reference
```

The output starts with `str`, followed by a generated word. To run any entry below, keep the imports and both class definitions, then **replace the three example statements inside `handle()` (`fake`, `value` and `print`) with that entry's entire Python block, preserving indentation**. Its explicit locale is part of the example; changing it can change the available methods, formats, parameters and return types. For `tar`/`zip`, the final number is the generated byte length rather than a dump of archive contents.

These calls are synchronous: do not add `await`. Each example starts a separate factory seeded with `7`, so it has an independent generator. The same seed reproduces the same call sequence only with the same dependency version, locale and inputs; clock-relative dates and unordered sets need additional care; UUID behavior is described for the recorded backend version. Generated identifiers and contact data can coincide with real values and must remain test fixtures.

Each entry separates the **Orionis typed contract** from the **actual backend signature**. `...` in a typed default means the stub does not record that default; it is not a value to pass. Locale variants show concrete differences. Methods use camelCase, while arguments retain native names such as `nb_elements` and `start_date`.

Types `T`/`TEnum` preserve the supplied value or Enum type; `Optional` permits `None`, and `Literal` restricts values. Containers, `Decimal`, dates, UUID objects and bytes retain their Python types: inspect `type(value)` before assigning them to a model or encoding JSON. `unique` requires hashable call arguments. The recorded backend normalizes supported dict/list/set results for comparison, but unsupported nested structures can still raise `TypeError`. It does not guarantee SQL uniqueness. See the [usage guide](/en/faker) for optional values, uniqueness and extension.

The temporal excerpts inside the command explicitly pass `UTC` when a native provider accepts `tzinfo`. In a booted application, omitting that argument on a built-in temporal provider uses `app.timezone`; explicit `None` preserves the backend's naive/native behavior. Exceptions from invalid arguments or missing optional dependencies propagate. Selecting a locale without a method raises `AttributeError`; a typed declaration does not make it available in every locale.
