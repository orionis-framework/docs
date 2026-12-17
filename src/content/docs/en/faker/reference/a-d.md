---
title: "Faker: providers A–D"
description: "Signatures, parameters, locales and examples for providers A-D."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


This reference covers **172 public names** in the A-D range. For Orionis **1.16.0**, the complete catalog contains **675 typed provider methods** (**694 declarations including overloads**), **7 dynamically exposed backend helpers** and **6 additional runtime-only providers**. Availability and concrete defaults below were checked against **Faker 40.69.0 and its 111 locales**. The Orionis typing file was originally derived from Faker 40.43.0: typed declarations and installed runtime signatures are shown separately instead of assuming they always match.

In an existing factory, use `self.fake`; in a service, use an owned `Fake` generator as in the [current project’s preview](/en/faker#generate-data-from-the-current-service-and-controller). Each entry uses `SampleFactory` only as a verification-fixture alias. Retain the entry’s explicit locale and choose providers available in the installed backend. Using Faker in the application requires no new model, migration or dependency version.

## Catalog index

[A-D](/en/faker/reference/a-d) · [E-H](/en/faker/reference/e-h) · [I-L](/en/faker/reference/i-l) · [M-P](/en/faker/reference/m-p) · [Q-T](/en/faker/reference/q-t) · [U-Z](/en/faker/reference/u-z)

<a id="faker-aadhaarid"></a>

## `aadhaarId`

`aadhaarId` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def aadhaarId() -> str
```

Actual signature for `en_IN`:

```text
fake.aadhaarId() -> str
```

Verified availability: 1 locale. Example locales: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.aadhaarId()
print(type(value).__name__, value)
```

<a id="faker-aba"></a>

## `aba`

`aba` generates fictional banking identifiers; formatting does not represent operational accounts.

Orionis typed contract:

```text
def aba() -> str
```

Actual signature for `en_US`:

```text
fake.aba() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.aba()
print(type(value).__name__, value)
```

<a id="faker-academicprefix"></a>

## `academicPrefix`

`academicPrefix` generates names and identity components for test profiles.

Orionis typed contract:

```text
def academicPrefix() -> str
```

Actual signature for `de_AT`:

```text
fake.academicPrefix() -> str
```

Verified availability: 1 locale. Example locales: `de_AT`.

```python
fake = SampleFactory(locale="de_AT", seed=7).fake
value = fake.academicPrefix()
print(type(value).__name__, value)
```

<a id="faker-academicsuffix"></a>

## `academicSuffix`

`academicSuffix` generates names and identity components for test profiles.

Orionis typed contract:

```text
def academicSuffix() -> str
```

Actual signature for `de_AT`:

```text
fake.academicSuffix() -> str
```

Verified availability: 1 locale. Example locales: `de_AT`.

```python
fake = SampleFactory(locale="de_AT", seed=7).fake
value = fake.academicSuffix()
print(type(value).__name__, value)
```

<a id="faker-address"></a>

## `address`

`address` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def address() -> str
```

Actual signature for `en_US`:

```text
fake.address() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.address()
print(type(value).__name__, value)
```

<a id="faker-addressdetail"></a>

## `addressDetail`

`addressDetail` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def addressDetail() -> str
```

Actual signature for `ko_KR`:

```text
fake.addressDetail() -> str
```

Verified availability: 1 locale. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.addressDetail()
print(type(value).__name__, value)
```

<a id="faker-administrativeunit"></a>

## `administrativeUnit`

`administrativeUnit` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def administrativeUnit() -> str
```

Actual signature for `en_US`:

```text
fake.administrativeUnit() -> str
```

Verified availability: 105 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.administrativeUnit()
print(type(value).__name__, value)
```

<a id="faker-amphoe"></a>

## `amphoe`

`amphoe` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def amphoe() -> str
```

Actual signature for `th_TH`:

```text
fake.amphoe() -> str
```

Verified availability: 2 locales. Example locales: `th`, `th_TH`.

```python
fake = SampleFactory(locale="th_TH", seed=7).fake
value = fake.amphoe()
print(type(value).__name__, value)
```

<a id="faker-ampm"></a>

## `amPm`

`amPm` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def amPm() -> str
```

Actual signature for `en_US`:

```text
fake.amPm() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.amPm()
print(type(value).__name__, value)
```

<a id="faker-androidplatformtoken"></a>

## `androidPlatformToken`

`androidPlatformToken` generates User-Agent strings and components for simulated clients.

Orionis typed contract:

```text
def androidPlatformToken() -> str
```

Actual signature for `en_US`:

```text
fake.androidPlatformToken() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.androidPlatformToken()
print(type(value).__name__, value)
```

<a id="faker-apecode"></a>

## `apeCode`

`apeCode` generates company names and expressions for test entities.

Orionis typed contract:

```text
def apeCode(version: str | None=...) -> str
```

Actual signature for `fr_CH`:

```text
fake.apeCode(version: str | None = 'naf-2003') -> str
```

| Parameter | Purpose |
| --- | --- |
| `version` | APE code version; naf-2003 requests NAF 2003 format. |

Verified availability: 2 locales. Example locales: `fr_CH`, `fr_FR`.

```python
fake = SampleFactory(locale="fr_CH", seed=7).fake
value = fake.apeCode()
print(type(value).__name__, value)
```

<a id="faker-area2landlinenumber"></a>

## `area2LandlineNumber`

`area2LandlineNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def area2LandlineNumber() -> str
```

Actual signature for `en_PH`:

```text
fake.area2LandlineNumber() -> str
```

Verified availability: 3 locales. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.area2LandlineNumber()
print(type(value).__name__, value)
```

<a id="faker-areacode"></a>

## `areaCode`

`areaCode` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def areaCode() -> str
```

Actual signature for `ar_AE`:

```text
fake.areaCode() -> str
```

Verified availability: 10 locales. Example locales: `ar_AE`, `ar_DZ`, `ar_JO`, `ar_PS`, `az_AZ`, `de_AT`, `en_AU`, `en_NZ`.

```python
fake = SampleFactory(locale="ar_AE", seed=7).fake
value = fake.areaCode()
print(type(value).__name__, value)
```

<a id="faker-areacodewithoutseparator"></a>

## `areaCodeWithoutSeparator`

`areaCodeWithoutSeparator` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def areaCodeWithoutSeparator() -> str
```

Actual signature for `fr_FR`:

```text
fake.areaCodeWithoutSeparator() -> str
```

Verified availability: 1 locale. Example locales: `fr_FR`.

```python
fake = SampleFactory(locale="fr_FR", seed=7).fake
value = fake.areaCodeWithoutSeparator()
print(type(value).__name__, value)
```

<a id="faker-areacodewithseparator"></a>

## `areaCodeWithSeparator`

`areaCodeWithSeparator` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def areaCodeWithSeparator() -> str
```

Actual signature for `fr_FR`:

```text
fake.areaCodeWithSeparator() -> str
```

Verified availability: 1 locale. Example locales: `fr_FR`.

```python
fake = SampleFactory(locale="fr_FR", seed=7).fake
value = fake.areaCodeWithSeparator()
print(type(value).__name__, value)
```

<a id="faker-areaname"></a>

## `areaName`

`areaName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def areaName() -> str
```

Actual signature for `bn_BD`:

```text
fake.areaName() -> str
```

Verified availability: 3 locales. Example locales: `bn_BD`, `en_BD`, `ja_JP`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.areaName()
print(type(value).__name__, value)
```

<a id="faker-asciicompanyemail"></a>

## `asciiCompanyEmail`

`asciiCompanyEmail` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def asciiCompanyEmail() -> str
```

Actual signature for `en_US`:

```text
fake.asciiCompanyEmail() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.asciiCompanyEmail()
print(type(value).__name__, value)
```

<a id="faker-asciiemail"></a>

## `asciiEmail`

`asciiEmail` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def asciiEmail() -> str
```

Actual signature for `en_US`:

```text
fake.asciiEmail() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.asciiEmail()
print(type(value).__name__, value)
```

<a id="faker-asciifreeemail"></a>

## `asciiFreeEmail`

`asciiFreeEmail` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def asciiFreeEmail() -> str
```

Actual signature for `en_US`:

```text
fake.asciiFreeEmail() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.asciiFreeEmail()
print(type(value).__name__, value)
```

<a id="faker-asciisafeemail"></a>

## `asciiSafeEmail`

`asciiSafeEmail` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def asciiSafeEmail() -> str
```

Actual signature for `en_US`:

```text
fake.asciiSafeEmail() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.asciiSafeEmail()
print(type(value).__name__, value)
```

<a id="faker-automobilelicenseplate"></a>

## `automobileLicensePlate`

`automobileLicensePlate` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def automobileLicensePlate() -> str
```

Actual signature for `en_PH`:

```text
fake.automobileLicensePlate() -> str
```

Verified availability: 3 locales. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.automobileLicensePlate()
print(type(value).__name__, value)
```

<a id="faker-autonomouscommunity"></a>

## `autonomousCommunity`

`autonomousCommunity` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def autonomousCommunity() -> str
```

Actual signature for `es_ES`:

```text
fake.autonomousCommunity() -> str
```

Verified availability: 2 locales. Example locales: `es_ES`, `es`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.autonomousCommunity()
print(type(value).__name__, value)
```

<a id="faker-bairro"></a>

## `bairro`

`bairro` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def bairro() -> str
```

Actual signature for `pt_BR`:

```text
fake.bairro() -> str
```

Verified availability: 1 locale. Example locales: `pt_BR`.

```python
fake = SampleFactory(locale="pt_BR", seed=7).fake
value = fake.bairro()
print(type(value).__name__, value)
```

<a id="faker-ban"></a>

## `ban`

`ban` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def ban() -> str
```

Actual signature for `ja_JP`:

```text
fake.ban() -> str
```

Verified availability: 1 locale. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.ban()
print(type(value).__name__, value)
```

<a id="faker-bank"></a>

## `bank`

`bank` generates fictional banking identifiers; formatting does not represent operational accounts.

Orionis typed contract:

```text
def bank() -> str
```

Actual signature for `en_US`:

```text
fake.bank() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.bank()
print(type(value).__name__, value)
```

<a id="faker-bankcountry"></a>

## `bankCountry`

`bankCountry` generates fictional banking identifiers; formatting does not represent operational accounts.

Orionis typed contract:

```text
def bankCountry() -> str
```

Actual signature for `en_US`:

```text
fake.bankCountry() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.bankCountry()
print(type(value).__name__, value)
```

<a id="faker-basicphonenumber"></a>

## `basicPhoneNumber`

`basicPhoneNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def basicPhoneNumber() -> str
```

Actual signature for `en_US`:

```text
fake.basicPhoneNumber() -> str
```

Verified availability: 37 locales. Example locales: `en_US`, `ar_AA`, `ar_BH`, `ar_EG`, `ar_SA`, `dk_DK`, `el_CY`, `en`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.basicPhoneNumber()
print(type(value).__name__, value)
```

<a id="faker-bayantelarea2landlinenumber"></a>

## `bayantelArea2LandlineNumber`

`bayantelArea2LandlineNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def bayantelArea2LandlineNumber() -> str
```

Actual signature for `en_PH`:

```text
fake.bayantelArea2LandlineNumber() -> str
```

Verified availability: 3 locales. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.bayantelArea2LandlineNumber()
print(type(value).__name__, value)
```

<a id="faker-bayantellandlineidentifier"></a>

## `bayantelLandlineIdentifier`

`bayantelLandlineIdentifier` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def bayantelLandlineIdentifier() -> str
```

Actual signature for `en_PH`:

```text
fake.bayantelLandlineIdentifier() -> str
```

Verified availability: 3 locales. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.bayantelLandlineIdentifier()
print(type(value).__name__, value)
```

<a id="faker-bban"></a>

## `bban`

`bban` generates fictional banking identifiers; formatting does not represent operational accounts.

Orionis typed contract:

```text
def bban() -> str
```

Actual signature for `en_US`:

```text
fake.bban() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.bban()
print(type(value).__name__, value)
```

<a id="faker-bic"></a>

## `bic`

`bic` generates fictional banking identifiers; formatting does not represent operational accounts.

Orionis typed contract:

```text
def bic() -> str
```

Actual signature for `ru_RU`:

```text
fake.bic() -> str
```

Verified availability: 1 locale. Example locales: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.bic()
print(type(value).__name__, value)
```

<a id="faker-binary"></a>

## `binary`

`binary` generates auxiliary test values and structures; return shape depends on the method.

Orionis typed contract:

```text
def binary(length: int=...) -> bytes
```

Actual signature for `en_US`:

```text
fake.binary(length: int = 1048576) -> bytes
```

| Parameter | Purpose |
| --- | --- |
| `length` | Value length/size; units depend on this provider. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.binary(length=16)
print(type(value).__name__, value)
```

<a id="faker-birthnumber"></a>

## `birthNumber`

`birthNumber` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def birthNumber() -> str
```

Actual signature for `cs_CZ`:

```text
fake.birthNumber() -> str
```

Verified availability: 2 locales. Example locales: `cs_CZ`, `sk_SK`.

```python
fake = SampleFactory(locale="cs_CZ", seed=7).fake
value = fake.birthNumber()
print(type(value).__name__, value)
```

<a id="faker-boolean"></a>

## `boolean`

Boolean with a `chance_of_getting_true` percentage chance of True.

Orionis typed contract:

```text
def boolean(chance_of_getting_true: int=...) -> bool
```

Actual signature for `en_US`:

```text
fake.boolean(chance_of_getting_true: int = 50) -> bool
```

| Parameter | Purpose |
| --- | --- |
| `chance_of_getting_true` | True percentage (0 to 100). |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.boolean()
print(type(value).__name__, value)
```

<a id="faker-borough"></a>

## `borough`

`borough` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def borough() -> str
```

Actual signature for `ko_KR`:

```text
fake.borough() -> str
```

Verified availability: 1 locale. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.borough()
print(type(value).__name__, value)
```

<a id="faker-bothify"></a>

## `bothify`

Replaces numeric/alphabetic template placeholders. Useful for SKU references; `#` generates digits and `?` letters from `letters`.

Orionis typed contract:

```text
def bothify(text: str=..., letters: str=...) -> str
```

Actual signature for `en_US`:

```text
fake.bothify(text: str = '## ??', letters: str = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ') -> str
```

| Parameter | Purpose |
| --- | --- |
| `text` | Template or text processed by the provider. |
| `letters` | Alphabetic character population. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.bothify()
print(type(value).__name__, value)
```

<a id="faker-brandsuffix"></a>

## `brandSuffix`

`brandSuffix` generates company names and expressions for test entities.

Orionis typed contract:

```text
def brandSuffix() -> str
```

Actual signature for `ko_KR`:

```text
fake.brandSuffix() -> str
```

Verified availability: 1 locale. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.brandSuffix()
print(type(value).__name__, value)
```

<a id="faker-bs"></a>

## `bs`

`bs` generates company names and expressions for test entities.

Orionis typed contract:

```text
def bs() -> str
```

Actual signature for `en_US`:

```text
fake.bs() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.bs()
print(type(value).__name__, value)
```

<a id="faker-buildingdong"></a>

## `buildingDong`

`buildingDong` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def buildingDong() -> str
```

Actual signature for `ko_KR`:

```text
fake.buildingDong() -> str
```

Verified availability: 1 locale. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.buildingDong()
print(type(value).__name__, value)
```

<a id="faker-buildingname"></a>

## `buildingName`

`buildingName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def buildingName() -> str
```

Actual signature for `bn_BD`:

```text
fake.buildingName() -> str
```

Verified availability: 7 locales. Example locales: `bn_BD`, `en_BD`, `en_PH`, `fil_PH`, `ja_JP`, `ko_KR`, `tl_PH`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.buildingName()
print(type(value).__name__, value)
```

<a id="faker-buildingnamesuffix"></a>

## `buildingNameSuffix`

`buildingNameSuffix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def buildingNameSuffix() -> str
```

Actual signature for `en_PH`:

```text
fake.buildingNameSuffix() -> str
```

Verified availability: 3 locales. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.buildingNameSuffix()
print(type(value).__name__, value)
```

<a id="faker-buildingnumber"></a>

## `buildingNumber`

`buildingNumber` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def buildingNumber() -> str
```

Actual signature for `en_US`:

```text
fake.buildingNumber() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.buildingNumber()
print(type(value).__name__, value)
```

<a id="faker-buildingnumbersegregated"></a>

## `buildingNumberSegregated`

`buildingNumberSegregated` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def buildingNumberSegregated() -> str
```

Actual signature for `ko_KR`:

```text
fake.buildingNumberSegregated() -> str
```

Verified availability: 1 locale. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.buildingNumberSegregated()
print(type(value).__name__, value)
```

<a id="faker-buildingnumberunderground"></a>

## `buildingNumberUnderground`

`buildingNumberUnderground` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def buildingNumberUnderground() -> str
```

Actual signature for `ko_KR`:

```text
fake.buildingNumberUnderground() -> str
```

Verified availability: 1 locale. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.buildingNumberUnderground()
print(type(value).__name__, value)
```

<a id="faker-buildingprefix"></a>

## `buildingPrefix`

`buildingPrefix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def buildingPrefix() -> str
```

Actual signature for `en_MS`:

```text
fake.buildingPrefix() -> str
```

Verified availability: 2 locales. Example locales: `en_MS`, `ne_NP`.

```python
fake = SampleFactory(locale="en_MS", seed=7).fake
value = fake.buildingPrefix()
print(type(value).__name__, value)
```

<a id="faker-buildingsuffix"></a>

## `buildingSuffix`

`buildingSuffix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def buildingSuffix() -> str
```

Actual signature for `ko_KR`:

```text
fake.buildingSuffix() -> str
```

Verified availability: 1 locale. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.buildingSuffix()
print(type(value).__name__, value)
```

<a id="faker-buildingunitnumber"></a>

## `buildingUnitNumber`

`buildingUnitNumber` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def buildingUnitNumber() -> str
```

Actual signature for `en_PH`:

```text
fake.buildingUnitNumber() -> str
```

Verified availability: 3 locales. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.buildingUnitNumber()
print(type(value).__name__, value)
```

<a id="faker-businessesinn"></a>

## `businessesInn`

`businessesInn` generates company names and expressions for test entities.

Orionis typed contract:

```text
def businessesInn() -> str
```

Actual signature for `ru_RU`:

```text
fake.businessesInn() -> str
```

Verified availability: 1 locale. Example locales: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.businessesInn()
print(type(value).__name__, value)
```

<a id="faker-businessesogrn"></a>

## `businessesOgrn`

`businessesOgrn` generates company names and expressions for test entities.

Orionis typed contract:

```text
def businessesOgrn() -> str
```

Actual signature for `ru_RU`:

```text
fake.businessesOgrn() -> str
```

Verified availability: 1 locale. Example locales: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.businessesOgrn()
print(type(value).__name__, value)
```

<a id="faker-canton"></a>

## `canton`

`canton` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def canton() -> tuple[str, str]
```

Actual signature for `de_CH`:

```text
fake.canton() -> Tuple[str, str]
```

Verified availability: 2 locales. Example locales: `de_CH`, `fr_CH`.

```python
fake = SampleFactory(locale="de_CH", seed=7).fake
value = fake.canton()
print(type(value).__name__, value)
```

<a id="faker-cantoncode"></a>

## `cantonCode`

`cantonCode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def cantonCode() -> str
```

Actual signature for `de_CH`:

```text
fake.cantonCode() -> str
```

Verified availability: 2 locales. Example locales: `de_CH`, `fr_CH`.

```python
fake = SampleFactory(locale="de_CH", seed=7).fake
value = fake.cantonCode()
print(type(value).__name__, value)
```

<a id="faker-cantonname"></a>

## `cantonName`

`cantonName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def cantonName() -> str
```

Actual signature for `de_CH`:

```text
fake.cantonName() -> str
```

Verified availability: 2 locales. Example locales: `de_CH`, `fr_CH`.

```python
fake = SampleFactory(locale="de_CH", seed=7).fake
value = fake.cantonName()
print(type(value).__name__, value)
```

<a id="faker-catchphrase"></a>

## `catchPhrase`

`catchPhrase` generates company names and expressions for test entities.

Orionis typed contract:

```text
def catchPhrase() -> str
```

Actual signature for `en_US`:

```text
fake.catchPhrase() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.catchPhrase()
print(type(value).__name__, value)
```

<a id="faker-catchphraseattribute"></a>

## `catchPhraseAttribute`

`catchPhraseAttribute` generates company names and expressions for test entities.

Orionis typed contract:

```text
def catchPhraseAttribute() -> str
```

Actual signature for `ar_DZ`:

```text
fake.catchPhraseAttribute() -> str
```

Verified availability: 5 locales. Example locales: `ar_DZ`, `fr_CH`, `fr_DZ`, `fr_FR`, `pt_BR`.

```python
fake = SampleFactory(locale="ar_DZ", seed=7).fake
value = fake.catchPhraseAttribute()
print(type(value).__name__, value)
```

<a id="faker-catchphrasenoun"></a>

## `catchPhraseNoun`

`catchPhraseNoun` generates company names and expressions for test entities.

Orionis typed contract:

```text
def catchPhraseNoun() -> str
```

Actual signature for `ar_DZ`:

```text
fake.catchPhraseNoun() -> str
```

Verified availability: 5 locales. Example locales: `ar_DZ`, `fr_CH`, `fr_DZ`, `fr_FR`, `pt_BR`.

```python
fake = SampleFactory(locale="ar_DZ", seed=7).fake
value = fake.catchPhraseNoun()
print(type(value).__name__, value)
```

<a id="faker-catchphraseverb"></a>

## `catchPhraseVerb`

`catchPhraseVerb` generates company names and expressions for test entities.

Orionis typed contract:

```text
def catchPhraseVerb() -> str
```

Actual signature for `ar_DZ`:

```text
fake.catchPhraseVerb() -> str
```

Verified availability: 5 locales. Example locales: `ar_DZ`, `fr_CH`, `fr_DZ`, `fr_FR`, `pt_BR`.

```python
fake = SampleFactory(locale="ar_DZ", seed=7).fake
value = fake.catchPhraseVerb()
print(type(value).__name__, value)
```

<a id="faker-cedula"></a>

## `cedula`

Generate Venezuelan identity-card text for an `es_VE` fixture. `cedula_type="V"` selects a Venezuelan card and `"E"` a foreigner's card; `None` chooses between them. Another value raises `ValueError`. The result is formatted text, not verified identity.

Runtime-only provider in the verified Faker 40.69.0 snapshot; Orionis 1.16.0's `_ProviderMethods` does not declare this name. An earlier backend can raise `AttributeError`.

Actual signature for `es_VE`:

```text
fake.cedula(cedula_type: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `cedula_type` | `"V"`, `"E"` or `None`; other values raise `ValueError`. |

Verified availability: 1 locale. Example locales: `es_VE`.

```python
fake = SampleFactory(locale="es_VE", seed=7).fake
value = fake.cedula(cedula_type="V")
print(type(value).__name__, value)
```

<a id="faker-cellphoneblock"></a>

## `cellphoneBlock`

`cellphoneBlock` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def cellphoneBlock() -> str
```

Actual signature for `es_CL`:

```text
fake.cellphoneBlock() -> str
```

Verified availability: 1 locale. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.cellphoneBlock()
print(type(value).__name__, value)
```

<a id="faker-cellphonenumber"></a>

## `cellphoneNumber`

`cellphoneNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def cellphoneNumber() -> str
```

Actual signature for `ar_AE`:

```text
fake.cellphoneNumber() -> str
```

Verified availability: 10 locales. Example locales: `ar_AE`, `ar_DZ`, `ar_JO`, `ar_PS`, `az_AZ`, `de_AT`, `de_CH`, `en_GB`.

```python
fake = SampleFactory(locale="ar_AE", seed=7).fake
value = fake.cellphoneNumber()
print(type(value).__name__, value)
```

<a id="faker-cellphoneprovidercode"></a>

## `cellphoneProviderCode`

`cellphoneProviderCode` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def cellphoneProviderCode() -> str
```

Actual signature for `ar_AE`:

```text
fake.cellphoneProviderCode() -> str
```

Verified availability: 1 locale. Example locales: `ar_AE`.

```python
fake = SampleFactory(locale="ar_AE", seed=7).fake
value = fake.cellphoneProviderCode()
print(type(value).__name__, value)
```

<a id="faker-century"></a>

## `century`

`century` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def century() -> str
```

Actual signature for `en_US`:

```text
fake.century() -> str
```

`th`, `th_TH`:

```text
fake.century(thai_digit: bool = False, buddhist_era: bool = True) -> str
```

| Parameter | Purpose |
| --- | --- |
| `thai_digit` | Uses Thai digits in provider output. |
| `buddhist_era` | Uses the Buddhist era for Thai-provider date representation. |

Actual locale variants:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ` and 102 more:

```text
fake.century() -> str
```

`th`, `th_TH`:

```text
fake.century(thai_digit: bool = False, buddhist_era: bool = True) -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.century()
print(type(value).__name__, value)
```

<a id="faker-checkingaccount"></a>

## `checkingAccount`

`checkingAccount` generates fictional banking identifiers; formatting does not represent operational accounts.

Orionis typed contract:

```text
def checkingAccount() -> str
```

Actual signature for `ru_RU`:

```text
fake.checkingAccount() -> str
```

Verified availability: 1 locale. Example locales: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.checkingAccount()
print(type(value).__name__, value)
```

<a id="faker-chome"></a>

## `chome`

`chome` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def chome() -> str
```

Actual signature for `ja_JP`:

```text
fake.chome() -> str
```

Verified availability: 1 locale. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.chome()
print(type(value).__name__, value)
```

<a id="faker-chrome"></a>

## `chrome`

`chrome` generates User-Agent strings and components for simulated clients.

Orionis typed contract:

```text
def chrome(version_from: int=..., version_to: int=..., build_from: int=..., build_to: int=...) -> str
```

Actual signature for `en_US`:

```text
fake.chrome(version_from: int = 13, version_to: int = 63, build_from: int = 800, build_to: int = 899) -> str
```

| Parameter | Purpose |
| --- | --- |
| `version_from` | Starting simulated Chrome version. |
| `version_to` | Ending simulated Chrome version. |
| `build_from` | Lower bound for the simulated Chrome build number. |
| `build_to` | Upper bound for the simulated Chrome build number. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.chrome()
print(type(value).__name__, value)
```

<a id="faker-cie"></a>

## `cie`

`cie` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def cie() -> str
```

Actual signature for `it_IT`:

```text
fake.cie() -> str
```

Verified availability: 1 locale. Example locales: `it_IT`.

```python
fake = SampleFactory(locale="it_IT", seed=7).fake
value = fake.cie()
print(type(value).__name__, value)
```

<a id="faker-cif"></a>

## `cif`

`cif` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def cif() -> str
```

Actual signature for `es_ES`:

```text
fake.cif() -> str
```

Verified availability: 3 locales. Example locales: `es_ES`, `es`, `es_CA`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.cif()
print(type(value).__name__, value)
```

<a id="faker-cin"></a>

## `cin`

`cin` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def cin() -> str
```

Actual signature for `pt_BR`:

```text
fake.cin() -> str
```

Verified availability: 1 locale. Example locales: `pt_BR`.

```python
fake = SampleFactory(locale="pt_BR", seed=7).fake
value = fake.cin()
print(type(value).__name__, value)
```

<a id="faker-city"></a>

## `city`

`city` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def city() -> str
```

Actual signature for `en_US`:

```text
fake.city() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.city()
print(type(value).__name__, value)
```

<a id="faker-cityadjective"></a>

## `cityAdjective`

`cityAdjective` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def cityAdjective() -> str
```

Actual signature for `es_MX`:

```text
fake.cityAdjective() -> str
```

Verified availability: 1 locale. Example locales: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.cityAdjective()
print(type(value).__name__, value)
```

<a id="faker-cityname"></a>

## `cityName`

`cityName` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def cityName() -> str
```

Actual signature for `bn_BD`:

```text
fake.cityName() -> str
```

Verified availability: 30 locales. Example locales: `bn_BD`, `cs_CZ`, `da_DK`, `de`, `de_AT`, `de_CH`, `de_DE`, `en_IN`.

```python
fake = SampleFactory(locale="bn_BD", seed=7).fake
value = fake.cityName()
print(type(value).__name__, value)
```

<a id="faker-citynamesuffix"></a>

## `cityNameSuffix`

`cityNameSuffix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def cityNameSuffix() -> str
```

Actual signature for `zh_TW`:

```text
fake.cityNameSuffix() -> str
```

Verified availability: 2 locales. Example locales: `zh_TW`, `zu_ZA`.

```python
fake = SampleFactory(locale="zh_TW", seed=7).fake
value = fake.cityNameSuffix()
print(type(value).__name__, value)
```

<a id="faker-citypart"></a>

## `cityPart`

`cityPart` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def cityPart() -> str
```

Actual signature for `hu_HU`:

```text
fake.cityPart() -> str
```

Verified availability: 1 locale. Example locales: `hu_HU`.

```python
fake = SampleFactory(locale="hu_HU", seed=7).fake
value = fake.cityPart()
print(type(value).__name__, value)
```

<a id="faker-cityprefix"></a>

## `cityPrefix`

`cityPrefix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def cityPrefix() -> str
```

Actual signature for `en_US`:

```text
fake.cityPrefix() -> str
```

Verified availability: 64 locales. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.cityPrefix()
print(type(value).__name__, value)
```

<a id="faker-cityprefixabbr"></a>

## `cityPrefixAbbr`

`cityPrefixAbbr` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def cityPrefixAbbr() -> str
```

Actual signature for `en_MS`:

```text
fake.cityPrefixAbbr() -> str
```

Verified availability: 1 locale. Example locales: `en_MS`.

```python
fake = SampleFactory(locale="en_MS", seed=7).fake
value = fake.cityPrefixAbbr()
print(type(value).__name__, value)
```

<a id="faker-citystate"></a>

## `cityState`

`cityState` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def cityState() -> str
```

Actual signature for `en_MS`:

```text
fake.cityState() -> str
```

Verified availability: 1 locale. Example locales: `en_MS`.

```python
fake = SampleFactory(locale="en_MS", seed=7).fake
value = fake.cityState()
print(type(value).__name__, value)
```

<a id="faker-citysuffix"></a>

## `citySuffix`

`citySuffix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def citySuffix() -> str
```

Actual signature for `en_US`:

```text
fake.citySuffix() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.citySuffix()
print(type(value).__name__, value)
```

<a id="faker-citywithpostcode"></a>

## `cityWithPostcode`

`cityWithPostcode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def cityWithPostcode() -> str
```

Actual signature for `cs_CZ`:

```text
fake.cityWithPostcode() -> str
```

Verified availability: 6 locales. Example locales: `cs_CZ`, `de`, `de_AT`, `de_DE`, `ro_RO`, `sk_SK`.

```python
fake = SampleFactory(locale="cs_CZ", seed=7).fake
value = fake.cityWithPostcode()
print(type(value).__name__, value)
```

<a id="faker-civilstatus"></a>

## `civilStatus`

`civilStatus` generates names and identity components for test profiles.

Orionis typed contract:

```text
def civilStatus() -> tuple[str, str]
```

Actual signature for `de_DE`:

```text
fake.civilStatus() -> Tuple[str, str]
```

Verified availability: 2 locales. Example locales: `de`, `de_DE`.

```python
fake = SampleFactory(locale="de_DE", seed=7).fake
value = fake.civilStatus()
print(type(value).__name__, value)
```

<a id="faker-civilstatuscode"></a>

## `civilStatusCode`

`civilStatusCode` generates names and identity components for test profiles.

Orionis typed contract:

```text
def civilStatusCode() -> str
```

Actual signature for `de_DE`:

```text
fake.civilStatusCode() -> str
```

Verified availability: 2 locales. Example locales: `de`, `de_DE`.

```python
fake = SampleFactory(locale="de_DE", seed=7).fake
value = fake.civilStatusCode()
print(type(value).__name__, value)
```

<a id="faker-civilstatusname"></a>

## `civilStatusName`

`civilStatusName` generates names and identity components for test profiles.

Orionis typed contract:

```text
def civilStatusName() -> str
```

Actual signature for `de_DE`:

```text
fake.civilStatusName() -> str
```

Verified availability: 2 locales. Example locales: `de`, `de_DE`.

```python
fake = SampleFactory(locale="de_DE", seed=7).fake
value = fake.civilStatusName()
print(type(value).__name__, value)
```

<a id="faker-clabe"></a>

## `clabe`

`clabe` generates fictional banking identifiers; formatting does not represent operational accounts.

Orionis typed contract:

```text
def clabe(bank_code: int | None=...) -> str
```

Actual signature for `es_MX`:

```text
fake.clabe(bank_code: int | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `bank_code` | Bank code used when generating CLABE. |

Verified availability: 1 locale. Example locales: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.clabe()
print(type(value).__name__, value)
```

<a id="faker-classificationnumber"></a>

## `classificationNumber`

`classificationNumber` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def classificationNumber() -> str
```

Actual signature for `ja_JP`:

```text
fake.classificationNumber() -> str
```

Verified availability: 1 locale. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.classificationNumber()
print(type(value).__name__, value)
```

<a id="faker-cnpj"></a>

## `cnpj`

`cnpj` generates company names and expressions for test entities.

Orionis typed contract:

```text
def cnpj(use_alphanumeric: bool=...) -> str
```

Actual signature for `pt_BR`:

```text
fake.cnpj(use_alphanumeric: bool = False) -> str
```

| Parameter | Purpose |
| --- | --- |
| `use_alphanumeric` | Allows the Brazilian company identifier alphanumeric format. |

Verified availability: 1 locale. Example locales: `pt_BR`.

```python
fake = SampleFactory(locale="pt_BR", seed=7).fake
value = fake.cnpj()
print(type(value).__name__, value)
```

<a id="faker-color"></a>

## `color`

`color` generates colors and representations for interface data.

Orionis typed contract:

```text
def color(hue: str | float | int | Sequence[int] | None=..., luminosity: str | None=..., color_format: str=...) -> str
```

Actual signature for `en_US`:

```text
fake.color(hue: str | float | int | Sequence[int] | None = None, luminosity: str | None = None, color_format: str = 'hex') -> str
```

| Parameter | Purpose |
| --- | --- |
| `hue` | Provider-supported hue or color family. |
| `luminosity` | Color luminosity category. |
| `color_format` | Color representation (provider-specific). |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.color()
print(type(value).__name__, value)
```

<a id="faker-colorhsl"></a>

## `colorHsl`

`colorHsl` generates colors and representations for interface data.

Orionis typed contract:

```text
def colorHsl(hue: str | float | int | Sequence[int] | None=..., luminosity: str | None=...) -> tuple[int, int, int]
```

Actual signature for `en_US`:

```text
fake.colorHsl(hue: str | float | int | Sequence[int] | None = None, luminosity: str | None = None) -> Tuple[int, int, int]
```

| Parameter | Purpose |
| --- | --- |
| `hue` | Provider-supported hue or color family. |
| `luminosity` | Color luminosity category. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.colorHsl()
print(type(value).__name__, value)
```

<a id="faker-colorhsv"></a>

## `colorHsv`

`colorHsv` generates colors and representations for interface data.

Orionis typed contract:

```text
def colorHsv(hue: str | float | int | Sequence[int] | None=..., luminosity: str | None=...) -> tuple[int, int, int]
```

Actual signature for `en_US`:

```text
fake.colorHsv(hue: str | float | int | Sequence[int] | None = None, luminosity: str | None = None) -> Tuple[int, int, int]
```

| Parameter | Purpose |
| --- | --- |
| `hue` | Provider-supported hue or color family. |
| `luminosity` | Color luminosity category. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.colorHsv()
print(type(value).__name__, value)
```

<a id="faker-colorname"></a>

## `colorName`

`colorName` generates colors and representations for interface data.

Orionis typed contract:

```text
def colorName() -> str
```

Actual signature for `en_US`:

```text
fake.colorName() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.colorName()
print(type(value).__name__, value)
```

<a id="faker-colorrgb"></a>

## `colorRgb`

`colorRgb` generates colors and representations for interface data.

Orionis typed contract:

```text
def colorRgb(hue: str | float | int | Sequence[int] | None=..., luminosity: str | None=...) -> tuple[int, int, int]
```

Actual signature for `en_US`:

```text
fake.colorRgb(hue: str | float | int | Sequence[int] | None = None, luminosity: str | None = None) -> Tuple[int, int, int]
```

| Parameter | Purpose |
| --- | --- |
| `hue` | Provider-supported hue or color family. |
| `luminosity` | Color luminosity category. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.colorRgb()
print(type(value).__name__, value)
```

<a id="faker-colorrgbfloat"></a>

## `colorRgbFloat`

`colorRgbFloat` generates colors and representations for interface data.

Orionis typed contract:

```text
def colorRgbFloat(hue: str | float | int | Sequence[int] | None=..., luminosity: str | None=...) -> tuple[float, float, float]
```

Actual signature for `en_US`:

```text
fake.colorRgbFloat(hue: str | float | int | Sequence[int] | None = None, luminosity: str | None = None) -> Tuple[float, float, float]
```

| Parameter | Purpose |
| --- | --- |
| `hue` | Provider-supported hue or color family. |
| `luminosity` | Color luminosity category. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.colorRgbFloat()
print(type(value).__name__, value)
```

<a id="faker-commonstreetname"></a>

## `commonStreetName`

`commonStreetName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def commonStreetName() -> str
```

Actual signature for `es_CL`:

```text
fake.commonStreetName() -> str
```

Verified availability: 1 locale. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.commonStreetName()
print(type(value).__name__, value)
```

<a id="faker-commune"></a>

## `commune`

`commune` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def commune() -> str
```

Actual signature for `es_CL`:

```text
fake.commune() -> str
```

Verified availability: 2 locales. Example locales: `es_CL`, `vi_VN`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.commune()
print(type(value).__name__, value)
```

<a id="faker-communeandregion"></a>

## `communeAndRegion`

`communeAndRegion` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def communeAndRegion() -> str
```

Actual signature for `es_CL`:

```text
fake.communeAndRegion() -> str
```

Verified availability: 1 locale. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.communeAndRegion()
print(type(value).__name__, value)
```

<a id="faker-communecode"></a>

## `communeCode`

`communeCode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def communeCode() -> str
```

Actual signature for `es_CL`:

```text
fake.communeCode() -> str
```

Verified availability: 1 locale. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.communeCode()
print(type(value).__name__, value)
```

<a id="faker-communename"></a>

## `communeName`

`communeName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def communeName() -> str
```

Actual signature for `vi_VN`:

```text
fake.communeName() -> str
```

Verified availability: 1 locale. Example locales: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.communeName()
print(type(value).__name__, value)
```

<a id="faker-communeprefix"></a>

## `communePrefix`

`communePrefix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def communePrefix() -> Any
```

Actual signature for `vi_VN`:

```text
fake.communePrefix()
```

Verified availability: 1 locale. Example locales: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.communePrefix()
print(type(value).__name__, value)
```

<a id="faker-company"></a>

## `company`

`company` generates company names and expressions for test entities.

Orionis typed contract:

```text
def company() -> str
```

Actual signature for `en_US`:

```text
fake.company() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.company()
print(type(value).__name__, value)
```

<a id="faker-companybusinessid"></a>

## `companyBusinessId`

`companyBusinessId` generates company names and expressions for test entities.

Orionis typed contract:

```text
def companyBusinessId() -> str
```

Actual signature for `fi_FI`:

```text
fake.companyBusinessId() -> str
```

Verified availability: 1 locale. Example locales: `fi_FI`.

```python
fake = SampleFactory(locale="fi_FI", seed=7).fake
value = fake.companyBusinessId()
print(type(value).__name__, value)
```

<a id="faker-companycategory"></a>

## `companyCategory`

`companyCategory` generates company names and expressions for test entities.

Orionis typed contract:

```text
def companyCategory() -> str
```

Actual signature for `ja_JP`:

```text
fake.companyCategory() -> str
```

Verified availability: 1 locale. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.companyCategory()
print(type(value).__name__, value)
```

<a id="faker-companycuit"></a>

## `companyCuit`

Generate an Argentine company CUIT string with a check digit for an `es_AR` fixture. It is a sample format, not evidence of a registered taxpayer or an unused real identifier.

Runtime-only provider in the verified Faker 40.69.0 snapshot; Orionis 1.16.0's `_ProviderMethods` does not declare this name. An earlier backend can raise `AttributeError`.

Actual signature for `es_AR`:

```text
fake.companyCuit() -> str
```

Verified availability: 1 locale. Example locales: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.companyCuit()
print(type(value).__name__, value)
```

<a id="faker-companyemail"></a>

## `companyEmail`

`companyEmail` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def companyEmail() -> str
```

Actual signature for `en_US`:

```text
fake.companyEmail() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.companyEmail()
print(type(value).__name__, value)
```

<a id="faker-companyid"></a>

## `companyId`

`companyId` generates company names and expressions for test entities.

Orionis typed contract:

```text
def companyId(use_alphanumeric: bool=...) -> str
```

Actual signature for `pt_BR`:

```text
fake.companyId(use_alphanumeric: bool = False) -> str
```

| Parameter | Purpose |
| --- | --- |
| `use_alphanumeric` | Allows the Brazilian company identifier alphanumeric format. |

Verified availability: 1 locale. Example locales: `pt_BR`.

```python
fake = SampleFactory(locale="pt_BR", seed=7).fake
value = fake.companyId()
print(type(value).__name__, value)
```

<a id="faker-companylimitedprefix"></a>

## `companyLimitedPrefix`

`companyLimitedPrefix` generates company names and expressions for test entities.

Orionis typed contract:

```text
def companyLimitedPrefix() -> str
```

Actual signature for `th_TH`:

```text
fake.companyLimitedPrefix() -> str
```

Verified availability: 2 locales. Example locales: `th`, `th_TH`.

```python
fake = SampleFactory(locale="th_TH", seed=7).fake
value = fake.companyLimitedPrefix()
print(type(value).__name__, value)
```

<a id="faker-companylimitedsuffix"></a>

## `companyLimitedSuffix`

`companyLimitedSuffix` generates company names and expressions for test entities.

Orionis typed contract:

```text
def companyLimitedSuffix() -> str
```

Actual signature for `th_TH`:

```text
fake.companyLimitedSuffix() -> str
```

Verified availability: 2 locales. Example locales: `th`, `th_TH`.

```python
fake = SampleFactory(locale="th_TH", seed=7).fake
value = fake.companyLimitedSuffix()
print(type(value).__name__, value)
```

<a id="faker-companynameword"></a>

## `companyNameWord`

`companyNameWord` generates company names and expressions for test entities.

Orionis typed contract:

```text
def companyNameWord() -> str
```

Actual signature for `ko_KR`:

```text
fake.companyNameWord() -> str
```

Verified availability: 1 locale. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.companyNameWord()
print(type(value).__name__, value)
```

<a id="faker-companyprefix"></a>

## `companyPrefix`

`companyPrefix` generates company names and expressions for test entities.

Orionis typed contract:

```text
def companyPrefix() -> str
```

Actual signature for `es_ES`:

```text
fake.companyPrefix() -> str
```

Verified availability: 13 locales. Example locales: `es_ES`, `es`, `es_CL`, `es_MX`, `id_ID`, `ja_JP`, `nl_NL`, `pl_PL`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.companyPrefix()
print(type(value).__name__, value)
```

<a id="faker-companyrut"></a>

## `companyRut`

`companyRut` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def companyRut() -> str
```

Actual signature for `es_CL`:

```text
fake.companyRut() -> str
```

Verified availability: 1 locale. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.companyRut()
print(type(value).__name__, value)
```

<a id="faker-companysuffix"></a>

## `companySuffix`

`companySuffix` generates company names and expressions for test entities.

Orionis typed contract:

```text
def companySuffix() -> str
```

Actual signature for `en_US`:

```text
fake.companySuffix() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.companySuffix()
print(type(value).__name__, value)
```

<a id="faker-companytype"></a>

## `companyType`

`companyType` generates company names and expressions for test entities.

Orionis typed contract:

```text
def companyType() -> str
```

Actual signature for `es_ES`:

```text
fake.companyType() -> str
```

Verified availability: 5 locales. Example locales: `es_ES`, `en_PH`, `es`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.companyType()
print(type(value).__name__, value)
```

<a id="faker-companyvat"></a>

## `companyVat`

`companyVat` generates company names and expressions for test entities.

Orionis typed contract:

```text
def companyVat() -> str
```

Actual signature for `fi_FI`:

```text
fake.companyVat() -> str
```

`fr_CH`, `fr_FR`:

```text
fake.companyVat(siren: str = '') -> str
```

| Parameter | Purpose |
| --- | --- |
| `siren` | SIREN incorporated into the RCS registry number. |

Actual locale variants:

`fi_FI`, `it_IT`, `pl_PL`:

```text
fake.companyVat() -> str
```

`fr_CH`, `fr_FR`:

```text
fake.companyVat(siren: str = '') -> str
```

Verified availability: 5 locales. Example locales: `fi_FI`, `fr_CH`, `fr_FR`, `it_IT`, `pl_PL`.

```python
fake = SampleFactory(locale="fi_FI", seed=7).fake
value = fake.companyVat()
print(type(value).__name__, value)
```

<a id="faker-concelho"></a>

## `concelho`

`concelho` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def concelho() -> str
```

Actual signature for `pt_PT`:

```text
fake.concelho() -> str
```

Verified availability: 1 locale. Example locales: `pt_PT`.

```python
fake = SampleFactory(locale="pt_PT", seed=7).fake
value = fake.concelho()
print(type(value).__name__, value)
```

<a id="faker-coordinate"></a>

## `coordinate`

`coordinate` generates coordinates and locations for geographic fixtures.

Orionis typed contract:

```text
def coordinate(center: float | None=..., radius: float | int=...) -> Decimal
```

Actual signature for `en_US`:

```text
fake.coordinate(center: float | None = None, radius: float | int = 0.001) -> decimal.Decimal
```

| Parameter | Purpose |
| --- | --- |
| `center` | Center coordinate around which the value is generated. |
| `radius` | Maximum coordinate distance from center. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.coordinate()
print(type(value).__name__, value)
```

<a id="faker-correspondentaccount"></a>

## `correspondentAccount`

`correspondentAccount` generates fictional banking identifiers; formatting does not represent operational accounts.

Orionis typed contract:

```text
def correspondentAccount() -> str
```

Actual signature for `ru_RU`:

```text
fake.correspondentAccount() -> str
```

Verified availability: 1 locale. Example locales: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.correspondentAccount()
print(type(value).__name__, value)
```

<a id="faker-country"></a>

## `country`

`country` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def country() -> str
```

Actual signature for `en_US`:

```text
fake.country() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.country()
print(type(value).__name__, value)
```

<a id="faker-countrycallingcode"></a>

## `countryCallingCode`

`countryCallingCode` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def countryCallingCode() -> str
```

Actual signature for `en_US`:

```text
fake.countryCallingCode() -> str
```

Verified availability: 108 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.countryCallingCode()
print(type(value).__name__, value)
```

<a id="faker-countrycode"></a>

## `countryCode`

`countryCode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def countryCode(representation: str=...) -> str
```

Actual signature for `en_US`:

```text
fake.countryCode(representation: str = 'alpha-2') -> str
```

| Parameter | Purpose |
| --- | --- |
| `representation` | Provider-supported country-code representation. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.countryCode()
print(type(value).__name__, value)
```

<a id="faker-county"></a>

## `county`

`county` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def county() -> str
```

Actual signature for `en_GB`:

```text
fake.county() -> str
```

Verified availability: 3 locales. Example locales: `en_GB`, `en_IE`, `hu_HU`.

```python
fake = SampleFactory(locale="en_GB", seed=7).fake
value = fake.county()
print(type(value).__name__, value)
```

<a id="faker-cpf"></a>

## `cpf`

`cpf` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def cpf() -> str
```

Actual signature for `pt_BR`:

```text
fake.cpf() -> str
```

Verified availability: 1 locale. Example locales: `pt_BR`.

```python
fake = SampleFactory(locale="pt_BR", seed=7).fake
value = fake.cpf()
print(type(value).__name__, value)
```

<a id="faker-creditcardexpire"></a>

## `creditCardExpire`

`creditCardExpire` generates fictional card formats; it does not generate usable payment instruments.

Orionis typed contract:

```text
def creditCardExpire(start: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., end: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., date_format: str=...) -> str
```

Actual signature for `en_US`:

```text
fake.creditCardExpire(start: datetime.date | datetime.datetime | datetime.timedelta | str | int = 'now', end: datetime.date | datetime.datetime | datetime.timedelta | str | int = '+10y', date_format: str = '%m/%y') -> str
```

| Parameter | Purpose |
| --- | --- |
| `start` | Starting expiry-date boundary. |
| `end` | Ending expiry-date boundary. |
| `date_format` | strftime format for date text. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.creditCardExpire()
print(type(value).__name__, value)
```

<a id="faker-creditcardfull"></a>

## `creditCardFull`

`creditCardFull` generates fictional card formats; it does not generate usable payment instruments.

Orionis typed contract:

```text
def creditCardFull(card_type: CardType | None=...) -> str
```

Actual signature for `en_US`:

```text
fake.creditCardFull(card_type: ~CardType | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `card_type` | Card category accepted by the native provider. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.creditCardFull()
print(type(value).__name__, value)
```

<a id="faker-creditcardnumber"></a>

## `creditCardNumber`

`creditCardNumber` generates fictional card formats; it does not generate usable payment instruments.

Orionis typed contract:

```text
def creditCardNumber(card_type: CardType | None=...) -> str
```

Actual signature for `en_US`:

```text
fake.creditCardNumber(card_type: ~CardType | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `card_type` | Card category accepted by the native provider. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.creditCardNumber()
print(type(value).__name__, value)
```

<a id="faker-creditcardprovider"></a>

## `creditCardProvider`

`creditCardProvider` generates fictional card formats; it does not generate usable payment instruments.

Orionis typed contract:

```text
def creditCardProvider(card_type: CardType | None=...) -> str
```

Actual signature for `en_US`:

```text
fake.creditCardProvider(card_type: ~CardType | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `card_type` | Card category accepted by the native provider. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.creditCardProvider()
print(type(value).__name__, value)
```

<a id="faker-creditcardsecuritycode"></a>

## `creditCardSecurityCode`

`creditCardSecurityCode` generates fictional card formats; it does not generate usable payment instruments.

Orionis typed contract:

```text
def creditCardSecurityCode(card_type: CardType | None=...) -> str
```

Actual signature for `en_US`:

```text
fake.creditCardSecurityCode(card_type: ~CardType | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `card_type` | Card category accepted by the native provider. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.creditCardSecurityCode()
print(type(value).__name__, value)
```

<a id="faker-cryptocurrency"></a>

## `cryptocurrency`

`cryptocurrency` generates currency names, symbols and codes for catalogs.

Orionis typed contract:

```text
def cryptocurrency() -> tuple[str, str]
```

Actual signature for `en_US`:

```text
fake.cryptocurrency() -> Tuple[str, str]
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.cryptocurrency()
print(type(value).__name__, value)
```

<a id="faker-cryptocurrencycode"></a>

## `cryptocurrencyCode`

`cryptocurrencyCode` generates currency names, symbols and codes for catalogs.

Orionis typed contract:

```text
def cryptocurrencyCode() -> str
```

Actual signature for `en_US`:

```text
fake.cryptocurrencyCode() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.cryptocurrencyCode()
print(type(value).__name__, value)
```

<a id="faker-cryptocurrencyname"></a>

## `cryptocurrencyName`

`cryptocurrencyName` generates currency names, symbols and codes for catalogs.

Orionis typed contract:

```text
def cryptocurrencyName() -> str
```

Actual signature for `en_US`:

```text
fake.cryptocurrencyName() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.cryptocurrencyName()
print(type(value).__name__, value)
```

<a id="faker-csv"></a>

## `csv`

Returns CSV as a string. data_columns uses native parser tokens; num_rows controls row count.

Orionis typed contract:

```text
def csv(header: Sequence[str] | None=..., data_columns: tuple[str, str]=..., num_rows: int=..., include_row_ids: bool=...) -> str
```

Actual signature for `en_US`:

```text
fake.csv(header: Sequence[str] | None = None, data_columns: Tuple[str, str] = ('{{name}}', '{{address}}'), num_rows: int = 10, include_row_ids: bool = False) -> str
```

| Parameter | Purpose |
| --- | --- |
| `header` | Column headings or None to omit them. |
| `data_columns` | Structure, column or generator-token definition. |
| `num_rows` | Number of serialized data rows. |
| `include_row_ids` | Adds a sequential row identifier. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.csv(num_rows=2)
print(type(value).__name__, value)
```

<a id="faker-cuil"></a>

## `cuil`

Generate an Argentine person's CUIL string with its prefix and check digit. Use it for `es_AR` format fixtures; it does not identify a verified worker.

Runtime-only provider in the verified Faker 40.69.0 snapshot; Orionis 1.16.0's `_ProviderMethods` does not declare this name. An earlier backend can raise `AttributeError`.

Actual signature for `es_AR`:

```text
fake.cuil() -> str
```

Verified availability: 1 locale. Example locales: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.cuil()
print(type(value).__name__, value)
```

<a id="faker-cuit"></a>

## `cuit`

Generate an Argentine CUIT for either a person or a company in `es_AR`. The provider selects between the personal CUIL and company-CUIT generators. It produces test text, not an operational tax identity.

Runtime-only provider in the verified Faker 40.69.0 snapshot; Orionis 1.16.0's `_ProviderMethods` does not declare this name. An earlier backend can raise `AttributeError`.

Actual signature for `es_AR`:

```text
fake.cuit() -> str
```

Verified availability: 1 locale. Example locales: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.cuit()
print(type(value).__name__, value)
```

<a id="faker-curp"></a>

## `curp`

`curp` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def curp() -> str
```

Actual signature for `es_MX`:

```text
fake.curp() -> str
```

Verified availability: 1 locale. Example locales: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.curp()
print(type(value).__name__, value)
```

<a id="faker-currency"></a>

## `currency`

`currency` generates currency names, symbols and codes for catalogs.

Orionis typed contract:

```text
def currency() -> tuple[str, str]
```

Actual signature for `en_US`:

```text
fake.currency() -> Tuple[str, str]
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.currency()
print(type(value).__name__, value)
```

<a id="faker-currencycode"></a>

## `currencyCode`

`currencyCode` generates currency names, symbols and codes for catalogs.

Orionis typed contract:

```text
def currencyCode() -> str
```

Actual signature for `en_US`:

```text
fake.currencyCode() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.currencyCode()
print(type(value).__name__, value)
```

<a id="faker-currencyname"></a>

## `currencyName`

`currencyName` generates currency names, symbols and codes for catalogs.

Orionis typed contract:

```text
def currencyName() -> str
```

Actual signature for `en_US`:

```text
fake.currencyName() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.currencyName()
print(type(value).__name__, value)
```

<a id="faker-currencysymbol"></a>

## `currencySymbol`

`currencySymbol` generates currency names, symbols and codes for catalogs.

Orionis typed contract:

```text
def currencySymbol(code: str | None=...) -> str
```

Actual signature for `en_US`:

```text
fake.currencySymbol(code: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `code` | Currency code for the requested symbol; None permits automatic selection. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.currencySymbol()
print(type(value).__name__, value)
```

<a id="faker-currentcountry"></a>

## `currentCountry`

`currentCountry` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def currentCountry() -> str
```

Actual signature for `en_US`:

```text
fake.currentCountry() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.currentCountry()
print(type(value).__name__, value)
```

<a id="faker-currentcountrycode"></a>

## `currentCountryCode`

`currentCountryCode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def currentCountryCode() -> str
```

Actual signature for `en_US`:

```text
fake.currentCountryCode() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.currentCountryCode()
print(type(value).__name__, value)
```

<a id="faker-date"></a>

## `date`

`date` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def date(pattern: str=..., end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> str
```

Actual signature for `en_US`:

```text
fake.date(pattern: str = '%Y-%m-%d', end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> str
```

`th`, `th_TH`:

```text
fake.date(pattern: str = '%-d %b %Y', end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, thai_digit: bool = False, buddhist_era: bool = True) -> str
```

| Parameter | Purpose |
| --- | --- |
| `pattern` | Provider-supported formatting pattern. |
| `end_datetime` | Ending datetime interval boundary. |
| `thai_digit` | Uses Thai digits in provider output. |
| `buddhist_era` | Uses the Buddhist era for Thai-provider date representation. |

Actual locale variants:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ` and 102 more:

```text
fake.date(pattern: str = '%Y-%m-%d', end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> str
```

`th`, `th_TH`:

```text
fake.date(pattern: str = '%-d %b %Y', end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, thai_digit: bool = False, buddhist_era: bool = True) -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.date()
print(type(value).__name__, value)
```

<a id="faker-datebetween"></a>

## `dateBetween`

`dateBetween` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateBetween(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., end_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=...) -> datetime.date
```

Actual signature for `en_US`:

```text
fake.dateBetween(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = '-30y', end_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = 'today') -> datetime.date
```

| Parameter | Purpose |
| --- | --- |
| `start_date` | Start boundary: date/time, relative interval or provider-supported format. |
| `end_date` | End date/time boundary or relative interval. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dateBetween()
print(type(value).__name__, value)
```

<a id="faker-datebetweendates"></a>

## `dateBetweenDates`

`dateBetweenDates` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateBetweenDates(date_start: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=..., date_end: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> datetime.date
```

Actual signature for `en_US`:

```text
fake.dateBetweenDates(date_start: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, date_end: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> datetime.date
```

| Parameter | Purpose |
| --- | --- |
| `date_start` | Starting date boundary. |
| `date_end` | Ending date boundary. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dateBetweenDates()
print(type(value).__name__, value)
```

<a id="faker-dateobject"></a>

## `dateObject`

`dateObject` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateObject(end_datetime: datetime.datetime | None=...) -> datetime.date
```

Actual signature for `en_US`:

```text
fake.dateObject(end_datetime: datetime.datetime | None = None) -> datetime.date
```

| Parameter | Purpose |
| --- | --- |
| `end_datetime` | Ending datetime interval boundary. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dateObject()
print(type(value).__name__, value)
```

<a id="faker-dateofbirth"></a>

## `dateOfBirth`

`dateOfBirth` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateOfBirth(tzinfo: datetime.tzinfo | None=..., minimum_age: int=..., maximum_age: int=...) -> datetime.date
```

Actual signature for `en_US`:

```text
fake.dateOfBirth(tzinfo: datetime.tzinfo | None = None, minimum_age: int = 0, maximum_age: int = 115) -> datetime.date
```

| Parameter | Purpose |
| --- | --- |
| `tzinfo` | Omit to use the application timezone. An explicit value, including `None`, is passed to the provider. |
| `minimum_age` | Minimum age for the birth date. |
| `maximum_age` | Maximum age for the birth date. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateOfBirth(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datethiscentury"></a>

## `dateThisCentury`

`dateThisCentury` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateThisCentury(before_today: bool=..., after_today: bool=...) -> datetime.date
```

Actual signature for `en_US`:

```text
fake.dateThisCentury(before_today: bool = True, after_today: bool = False) -> datetime.date
```

| Parameter | Purpose |
| --- | --- |
| `before_today` | Allows dates before today within the period. |
| `after_today` | Allows dates after today within the period. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dateThisCentury()
print(type(value).__name__, value)
```

<a id="faker-datethisdecade"></a>

## `dateThisDecade`

`dateThisDecade` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateThisDecade(before_today: bool=..., after_today: bool=...) -> datetime.date
```

Actual signature for `en_US`:

```text
fake.dateThisDecade(before_today: bool = True, after_today: bool = False) -> datetime.date
```

| Parameter | Purpose |
| --- | --- |
| `before_today` | Allows dates before today within the period. |
| `after_today` | Allows dates after today within the period. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dateThisDecade()
print(type(value).__name__, value)
```

<a id="faker-datethismonth"></a>

## `dateThisMonth`

`dateThisMonth` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateThisMonth(before_today: bool=..., after_today: bool=...) -> datetime.date
```

Actual signature for `en_US`:

```text
fake.dateThisMonth(before_today: bool = True, after_today: bool = False) -> datetime.date
```

| Parameter | Purpose |
| --- | --- |
| `before_today` | Allows dates before today within the period. |
| `after_today` | Allows dates after today within the period. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dateThisMonth()
print(type(value).__name__, value)
```

<a id="faker-datethisyear"></a>

## `dateThisYear`

`dateThisYear` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateThisYear(before_today: bool=..., after_today: bool=...) -> datetime.date
```

Actual signature for `en_US`:

```text
fake.dateThisYear(before_today: bool = True, after_today: bool = False) -> datetime.date
```

| Parameter | Purpose |
| --- | --- |
| `before_today` | Allows dates before today within the period. |
| `after_today` | Allows dates after today within the period. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dateThisYear()
print(type(value).__name__, value)
```

<a id="faker-datetime"></a>

## `dateTime`

`dateTime` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateTime(tzinfo: datetime.tzinfo | None=..., end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> datetime.datetime
```

Actual signature for `en_US`:

```text
fake.dateTime(tzinfo: datetime.tzinfo | None = None, end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> datetime.datetime
```

| Parameter | Purpose |
| --- | --- |
| `tzinfo` | Omit to use the application timezone. An explicit value, including `None`, is passed to the provider. |
| `end_datetime` | Ending datetime interval boundary. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTime(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datetimead"></a>

## `dateTimeAd`

`dateTimeAd` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateTimeAd(tzinfo: datetime.tzinfo | None=..., end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=..., start_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=...) -> datetime.datetime
```

Actual signature for `en_US`:

```text
fake.dateTimeAd(tzinfo: datetime.tzinfo | None = None, end_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, start_datetime: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None) -> datetime.datetime
```

| Parameter | Purpose |
| --- | --- |
| `tzinfo` | Omit to use the application timezone. An explicit value, including `None`, is passed to the provider. |
| `end_datetime` | Ending datetime interval boundary. |
| `start_datetime` | Starting datetime interval boundary. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTimeAd(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datetimebetween"></a>

## `dateTimeBetween`

`dateTimeBetween` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateTimeBetween(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., end_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., tzinfo: datetime.tzinfo | None=...) -> datetime.datetime
```

Actual signature for `en_US`:

```text
fake.dateTimeBetween(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = '-30y', end_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = 'now', tzinfo: datetime.tzinfo | None = None) -> datetime.datetime
```

| Parameter | Purpose |
| --- | --- |
| `start_date` | Start boundary: date/time, relative interval or provider-supported format. |
| `end_date` | End date/time boundary or relative interval. |
| `tzinfo` | Omit to use the application timezone. An explicit value, including `None`, is passed to the provider. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTimeBetween(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datetimebetweendates"></a>

## `dateTimeBetweenDates`

`dateTimeBetweenDates` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateTimeBetweenDates(datetime_start: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=..., datetime_end: datetime.date | datetime.datetime | datetime.timedelta | str | int | None=..., tzinfo: datetime.tzinfo | None=...) -> datetime.datetime
```

Actual signature for `en_US`:

```text
fake.dateTimeBetweenDates(datetime_start: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, datetime_end: datetime.date | datetime.datetime | datetime.timedelta | str | int | None = None, tzinfo: datetime.tzinfo | None = None) -> datetime.datetime
```

| Parameter | Purpose |
| --- | --- |
| `datetime_start` | Starting datetime boundary. |
| `datetime_end` | Ending datetime boundary. |
| `tzinfo` | Omit to use the application timezone. An explicit value, including `None`, is passed to the provider. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTimeBetweenDates(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datetimethiscentury"></a>

## `dateTimeThisCentury`

`dateTimeThisCentury` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateTimeThisCentury(before_now: bool=..., after_now: bool=..., tzinfo: datetime.tzinfo | None=...) -> datetime.datetime
```

Actual signature for `en_US`:

```text
fake.dateTimeThisCentury(before_now: bool = True, after_now: bool = False, tzinfo: datetime.tzinfo | None = None) -> datetime.datetime
```

| Parameter | Purpose |
| --- | --- |
| `before_now` | Allows datetimes before the current moment within the period. |
| `after_now` | Allows datetimes after the current moment within the period. |
| `tzinfo` | Omit to use the application timezone. An explicit value, including `None`, is passed to the provider. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTimeThisCentury(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datetimethisdecade"></a>

## `dateTimeThisDecade`

`dateTimeThisDecade` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateTimeThisDecade(before_now: bool=..., after_now: bool=..., tzinfo: datetime.tzinfo | None=...) -> datetime.datetime
```

Actual signature for `en_US`:

```text
fake.dateTimeThisDecade(before_now: bool = True, after_now: bool = False, tzinfo: datetime.tzinfo | None = None) -> datetime.datetime
```

| Parameter | Purpose |
| --- | --- |
| `before_now` | Allows datetimes before the current moment within the period. |
| `after_now` | Allows datetimes after the current moment within the period. |
| `tzinfo` | Omit to use the application timezone. An explicit value, including `None`, is passed to the provider. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTimeThisDecade(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datetimethismonth"></a>

## `dateTimeThisMonth`

`dateTimeThisMonth` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateTimeThisMonth(before_now: bool=..., after_now: bool=..., tzinfo: datetime.tzinfo | None=...) -> datetime.datetime
```

Actual signature for `en_US`:

```text
fake.dateTimeThisMonth(before_now: bool = True, after_now: bool = False, tzinfo: datetime.tzinfo | None = None) -> datetime.datetime
```

| Parameter | Purpose |
| --- | --- |
| `before_now` | Allows datetimes before the current moment within the period. |
| `after_now` | Allows datetimes after the current moment within the period. |
| `tzinfo` | Omit to use the application timezone. An explicit value, including `None`, is passed to the provider. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTimeThisMonth(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-datetimethisyear"></a>

## `dateTimeThisYear`

`dateTimeThisYear` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dateTimeThisYear(before_now: bool=..., after_now: bool=..., tzinfo: datetime.tzinfo | None=...) -> datetime.datetime
```

Actual signature for `en_US`:

```text
fake.dateTimeThisYear(before_now: bool = True, after_now: bool = False, tzinfo: datetime.tzinfo | None = None) -> datetime.datetime
```

| Parameter | Purpose |
| --- | --- |
| `before_now` | Allows datetimes before the current moment within the period. |
| `after_now` | Allows datetimes after the current moment within the period. |
| `tzinfo` | Omit to use the application timezone. An explicit value, including `None`, is passed to the provider. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale='en_US', seed=7).fake
value = fake.dateTimeThisYear(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-dayofmonth"></a>

## `dayOfMonth`

`dayOfMonth` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dayOfMonth() -> str
```

Actual signature for `en_US`:

```text
fake.dayOfMonth() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dayOfMonth()
print(type(value).__name__, value)
```

<a id="faker-dayofweek"></a>

## `dayOfWeek`

`dayOfWeek` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dayOfWeek() -> str
```

Actual signature for `en_US`:

```text
fake.dayOfWeek() -> str
```

`es_ES`, `az_AZ`, `cs_CZ`, `da_DK`, `de`, `de_AT`, `de_DE`, `el_GR`, `es`, `es_AR`, `es_CL`, `fil_PH`, `hy_AM`, `it_IT`, `ka_GE`, `nl_NL`, `pl_PL`, `pt_BR`, `pt_PT`, `ro_RO`, `sk_SK`, `tl_PH`, `tr_TR`, `vi_VN`:

```text
fake.dayOfWeek()
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dayOfWeek()
print(type(value).__name__, value)
```

<a id="faker-dayofweekinguj"></a>

## `dayOfWeekInGuj`

`dayOfWeekInGuj` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def dayOfWeekInGuj() -> str
```

Actual signature for `gu_IN`:

```text
fake.dayOfWeekInGuj() -> str
```

Verified availability: 1 locale. Example locales: `gu_IN`.

```python
fake = SampleFactory(locale="gu_IN", seed=7).fake
value = fake.dayOfWeekInGuj()
print(type(value).__name__, value)
```

<a id="faker-delarguments"></a>

## `delArguments`

Deletes a parser argument or group. Missing groups return None; missing arguments in an existing group may raise KeyError.

Helper accessible through dynamic facade dispatch; not declared in `_ProviderMethods`.

Actual signature for `en_US`:

```text
fake.delArguments(group: str, argument: str | None = None) -> Any
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
fake.setArguments("small", {"min_value": 1, "max_value": 3})
value = fake.delArguments("small", "max_value")
print(type(value).__name__, value)
```

<a id="faker-department"></a>

## `department`

`department` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def department() -> str
```

Actual signature for `es_CO`:

```text
fake.department() -> str
```

`fr_FR`:

```text
fake.department() -> Tuple[str, str]
```

Verified availability: 2 locales. Example locales: `es_CO`, `fr_FR`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.department()
print(type(value).__name__, value)
```

<a id="faker-departmentcode"></a>

## `departmentCode`

`departmentCode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def departmentCode() -> str
```

Actual signature for `es_CO`:

```text
fake.departmentCode() -> str
```

Verified availability: 1 locale. Example locales: `es_CO`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.departmentCode()
print(type(value).__name__, value)
```

<a id="faker-departmentname"></a>

## `departmentName`

`departmentName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def departmentName() -> str
```

Actual signature for `fr_FR`:

```text
fake.departmentName() -> str
```

Verified availability: 1 locale. Example locales: `fr_FR`.

```python
fake = SampleFactory(locale="fr_FR", seed=7).fake
value = fake.departmentName()
print(type(value).__name__, value)
```

<a id="faker-departmentnumber"></a>

## `departmentNumber`

`departmentNumber` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def departmentNumber() -> str
```

Actual signature for `fr_FR`:

```text
fake.departmentNumber() -> str
```

Verified availability: 1 locale. Example locales: `fr_FR`.

```python
fake = SampleFactory(locale="fr_FR", seed=7).fake
value = fake.departmentNumber()
print(type(value).__name__, value)
```

<a id="faker-dga"></a>

## `dga`

`dga` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def dga(year: int | None=..., month: int | None=..., day: int | None=..., tld: str | None=..., length: int | None=...) -> str
```

Actual signature for `en_US`:

```text
fake.dga(year: int | None = None, month: int | None = None, day: int | None = None, tld: str | None = None, length: int | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `year` | Year generated or evaluated by this provider. |
| `month` | Month used by the simulated domain algorithm. |
| `day` | Day used by the simulated domain algorithm. |
| `tld` | Top-level domain for the generated domain. |
| `length` | Value length/size; units depend on this provider. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dga()
print(type(value).__name__, value)
```

<a id="faker-dialingcode"></a>

## `dialingCode`

`dialingCode` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def dialingCode() -> str
```

Actual signature for `de_AT`:

```text
fake.dialingCode() -> str
```

Verified availability: 2 locales. Example locales: `de_AT`, `de_CH`.

```python
fake = SampleFactory(locale="de_AT", seed=7).fake
value = fake.dialingCode()
print(type(value).__name__, value)
```

<a id="faker-diplomaticlicenseplate"></a>

## `diplomaticLicensePlate`

`diplomaticLicensePlate` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def diplomaticLicensePlate() -> str
```

Actual signature for `uk_UA`:

```text
fake.diplomaticLicensePlate() -> str
```

Verified availability: 1 locale. Example locales: `uk_UA`.

```python
fake = SampleFactory(locale="uk_UA", seed=7).fake
value = fake.diplomaticLicensePlate()
print(type(value).__name__, value)
```

<a id="faker-district"></a>

## `district`

`district` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def district() -> str
```

Actual signature for `ar_PS`:

```text
fake.district() -> str
```

Verified availability: 4 locales. Example locales: `ar_PS`, `az_AZ`, `ne_NP`, `zh_CN`.

```python
fake = SampleFactory(locale="ar_PS", seed=7).fake
value = fake.district()
print(type(value).__name__, value)
```

<a id="faker-districtsuffix"></a>

## `districtSuffix`

`districtSuffix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def districtSuffix() -> str
```

Actual signature for `az_AZ`:

```text
fake.districtSuffix() -> str
```

Verified availability: 1 locale. Example locales: `az_AZ`.

```python
fake = SampleFactory(locale="az_AZ", seed=7).fake
value = fake.districtSuffix()
print(type(value).__name__, value)
```

<a id="faker-distrito"></a>

## `distrito`

`distrito` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def distrito() -> str
```

Actual signature for `pt_PT`:

```text
fake.distrito() -> str
```

Verified availability: 1 locale. Example locales: `pt_PT`.

```python
fake = SampleFactory(locale="pt_PT", seed=7).fake
value = fake.distrito()
print(type(value).__name__, value)
```

<a id="faker-dkstreetname"></a>

## `dkStreetName`

`dkStreetName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def dkStreetName() -> str
```

Actual signature for `da_DK`:

```text
fake.dkStreetName() -> str
```

Verified availability: 1 locale. Example locales: `da_DK`.

```python
fake = SampleFactory(locale="da_DK", seed=7).fake
value = fake.dkStreetName()
print(type(value).__name__, value)
```

<a id="faker-dni"></a>

## `dni`

Generate an Argentine DNI number as a string in `es_AR`. Keep it as text when the destination field represents an identifier. It is generated sample data, without identity validation or global uniqueness.

Runtime-only provider in the verified Faker 40.69.0 snapshot; Orionis 1.16.0's `_ProviderMethods` does not declare this name. An earlier backend can raise `AttributeError`.

Actual signature for `es_AR`:

```text
fake.dni() -> str
```

Verified availability: 1 locale. Example locales: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.dni()
print(type(value).__name__, value)
```

<a id="faker-doi"></a>

## `doi`

`doi` generates simulated DOI identifiers for test publications.

Orionis typed contract:

```text
def doi() -> str
```

Actual signature for `en_US`:

```text
fake.doi() -> str
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.doi()
print(type(value).__name__, value)
```

<a id="faker-domainname"></a>

## `domainName`

`domainName` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def domainName(levels: int=...) -> str
```

Actual signature for `en_US`:

```text
fake.domainName(levels: int = 1) -> str
```

| Parameter | Purpose |
| --- | --- |
| `levels` | Number of domain/hostname levels. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.domainName()
print(type(value).__name__, value)
```

<a id="faker-domainword"></a>

## `domainWord`

`domainWord` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def domainWord() -> str
```

Actual signature for `en_US`:

```text
fake.domainWord() -> str
```

`zh_TW`:

```text
fake.domainWord()
```

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.domainWord()
print(type(value).__name__, value)
```

<a id="faker-dsv"></a>

## `dsv`

Returns delimited text; dialect and fmtparams are passed to the CSV writer.

Orionis typed contract:

```text
def dsv(dialect: str=..., header: Sequence[str] | None=..., data_columns: tuple[str, str]=..., num_rows: int=..., include_row_ids: bool=..., **fmtparams: Any) -> str
```

Actual signature for `en_US`:

```text
fake.dsv(dialect: str = 'faker-csv', header: Sequence[str] | None = None, data_columns: Tuple[str, str] = ('{{name}}', '{{address}}'), num_rows: int = 10, include_row_ids: bool = False, **fmtparams: Any) -> str
```

| Parameter | Purpose |
| --- | --- |
| `dialect` | CSV writer dialect. |
| `header` | Column headings or None to omit them. |
| `data_columns` | Structure, column or generator-token definition. |
| `num_rows` | Number of serialized data rows. |
| `include_row_ids` | Adds a sequential row identifier. |
| `fmtparams` | Additional native CSV writer options. |

Verified availability: 111 locales. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.dsv(num_rows=2)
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
