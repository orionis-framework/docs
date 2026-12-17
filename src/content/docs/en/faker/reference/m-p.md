---
title: "Faker: providers M–P"
description: "Signatures, parameters, locales and examples for providers M-P."
editUrl: true
lastUpdated: false
---

This guide starts from **your existing, configured and running Orionis application**. Work from its root and preserve its environment, `APP_KEY`, configuration, models, bootstrap and routes. Add only missing components; integrate examples into existing files or routes without overwriting them. The following commands use that same application's native runtime.


This page covers **151 names** in the M-P range. The complete catalog includes **675 typed provider methods (694 signatures including overloads)**, **7 backend helpers** and **6 additional runtime providers**. The typed declarations belong to Orionis **1.16.0** and were derived from Faker 40.43.0. The concrete signatures and locale availability below were rechecked with **Faker 40.69.0 across its 111 locales**. The backend can evolve independently of Orionis, so these runtime details are a versioned snapshot, not a guarantee about every dependency version.

In an existing factory, use `self.fake`; in a service, use an owned `Fake` generator as in the [current project’s preview](/en/faker#generate-data-from-the-current-service-and-controller). Each entry uses `SampleFactory` only as a verification-fixture alias. Retain the entry’s explicit locale and choose providers available in the installed backend. Using Faker in the application requires no new model, migration or dependency version.

## Catalog index

[A-D](/en/faker/reference/a-d) · [E-H](/en/faker/reference/e-h) · [I-L](/en/faker/reference/i-l) · [M-P](/en/faker/reference/m-p) · [Q-T](/en/faker/reference/q-t) · [U-Z](/en/faker/reference/u-z)

<a id="faker-macaddress"></a>

## `macAddress`

`macAddress` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def macAddress(multicast: bool=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.macAddress(multicast: bool = False) -> str
```

| Parameter | Purpose |
| --- | --- |
| `multicast` | Controls the MAC multicast bit. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.macAddress()
print(type(value).__name__, value)
```

<a id="faker-macplatformtoken"></a>

## `macPlatformToken`

`macPlatformToken` generates User-Agent strings and components for simulated clients.

Orionis typed contract:

```text
def macPlatformToken() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.macPlatformToken() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.macPlatformToken()
print(type(value).__name__, value)
```

<a id="faker-macprocessor"></a>

## `macProcessor`

`macProcessor` generates User-Agent strings and components for simulated clients.

Orionis typed contract:

```text
def macProcessor() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.macProcessor() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.macProcessor()
print(type(value).__name__, value)
```

<a id="faker-md5"></a>

## `md5`

MD5 digest of random data for fixtures; does not replace the Hash facade for passwords.

Orionis typed contract:

```text
def md5() -> str
def md5(raw_output: Literal[True]) -> bytes
def md5(raw_output: Literal[False]) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.md5(raw_output: bool = False) -> bytes | str
```

| Parameter | Purpose |
| --- | --- |
| `raw_output` | Requests binary/native output rather than usual text. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.md5()
print(type(value).__name__, value)
```

<a id="faker-metromanilaaddress"></a>

## `metroManilaAddress`

`metroManilaAddress` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def metroManilaAddress() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.metroManilaAddress() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.metroManilaAddress()
print(type(value).__name__, value)
```

<a id="faker-metromanilalgu"></a>

## `metroManilaLgu`

`metroManilaLgu` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def metroManilaLgu() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.metroManilaLgu() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.metroManilaLgu()
print(type(value).__name__, value)
```

<a id="faker-metromanilapostcode"></a>

## `metroManilaPostcode`

`metroManilaPostcode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def metroManilaPostcode() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.metroManilaPostcode() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.metroManilaPostcode()
print(type(value).__name__, value)
```

<a id="faker-metropolitancity"></a>

## `metropolitanCity`

`metropolitanCity` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def metropolitanCity() -> str
```

Actual signature for `ko_KR` (Faker 40.69.0):

```text
fake.metropolitanCity() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.metropolitanCity()
print(type(value).__name__, value)
```

<a id="faker-middlename"></a>

## `middleName`

`middleName` generates names and identity components for test profiles.

Orionis typed contract:

```text
def middleName() -> str
```

Actual signature for `is_IS` (Faker 40.69.0):

```text
fake.middleName() -> str
```

Verified availability: 5 locales in Faker 40.69.0. Example locales: `is_IS`, `or_IN`, `ru_RU`, `uk_UA`, `vi_VN`.

```python
fake = SampleFactory(locale="is_IS", seed=7).fake
value = fake.middleName()
print(type(value).__name__, value)
```

<a id="faker-middlenamefemale"></a>

## `middleNameFemale`

`middleNameFemale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def middleNameFemale() -> str
```

Actual signature for `ru_RU` (Faker 40.69.0):

```text
fake.middleNameFemale() -> str
```

Verified availability: 2 locales in Faker 40.69.0. Example locales: `ru_RU`, `uk_UA`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.middleNameFemale()
print(type(value).__name__, value)
```

<a id="faker-middlenamemale"></a>

## `middleNameMale`

`middleNameMale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def middleNameMale() -> str
```

Actual signature for `ru_RU` (Faker 40.69.0):

```text
fake.middleNameMale() -> str
```

Verified availability: 2 locales in Faker 40.69.0. Example locales: `ru_RU`, `uk_UA`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.middleNameMale()
print(type(value).__name__, value)
```

<a id="faker-militaryapo"></a>

## `militaryApo`

`militaryApo` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def militaryApo() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.militaryApo() -> str
```

Verified availability: 46 locales in Faker 40.69.0. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.militaryApo()
print(type(value).__name__, value)
```

<a id="faker-militarydpo"></a>

## `militaryDpo`

`militaryDpo` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def militaryDpo() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.militaryDpo() -> str
```

Verified availability: 46 locales in Faker 40.69.0. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.militaryDpo()
print(type(value).__name__, value)
```

<a id="faker-militaryship"></a>

## `militaryShip`

`militaryShip` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def militaryShip() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.militaryShip() -> str
```

Verified availability: 46 locales in Faker 40.69.0. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.militaryShip()
print(type(value).__name__, value)
```

<a id="faker-militarystate"></a>

## `militaryState`

`militaryState` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def militaryState() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.militaryState() -> str
```

Verified availability: 46 locales in Faker 40.69.0. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.militaryState()
print(type(value).__name__, value)
```

<a id="faker-mimetype"></a>

## `mimeType`

`mimeType` generates fictional filenames, paths and media types; it does not create files on disk.

Orionis typed contract:

```text
def mimeType(category: str | None=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.mimeType(category: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `category` | Provider data category. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.mimeType()
print(type(value).__name__, value)
```

<a id="faker-mindanaoprovince"></a>

## `mindanaoProvince`

`mindanaoProvince` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def mindanaoProvince() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.mindanaoProvince() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.mindanaoProvince()
print(type(value).__name__, value)
```

<a id="faker-mindanaoprovinceaddress"></a>

## `mindanaoProvinceAddress`

`mindanaoProvinceAddress` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def mindanaoProvinceAddress() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.mindanaoProvinceAddress() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.mindanaoProvinceAddress()
print(type(value).__name__, value)
```

<a id="faker-mindanaoprovincepostcode"></a>

## `mindanaoProvincePostcode`

`mindanaoProvincePostcode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def mindanaoProvincePostcode() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.mindanaoProvincePostcode() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.mindanaoProvincePostcode()
print(type(value).__name__, value)
```

<a id="faker-minguoyear"></a>

## `minguoYear`

`minguoYear` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def minguoYear() -> str
```

Actual signature for `zh_TW` (Faker 40.69.0):

```text
fake.minguoYear() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `zh_TW`.

```python
fake = SampleFactory(locale="zh_TW", seed=7).fake
value = fake.minguoYear()
print(type(value).__name__, value)
```

<a id="faker-miscarea2landlinenumber"></a>

## `miscArea2LandlineNumber`

`miscArea2LandlineNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def miscArea2LandlineNumber() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.miscArea2LandlineNumber() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.miscArea2LandlineNumber()
print(type(value).__name__, value)
```

<a id="faker-misclandlineidentifier"></a>

## `miscLandlineIdentifier`

`miscLandlineIdentifier` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def miscLandlineIdentifier() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.miscLandlineIdentifier() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.miscLandlineIdentifier()
print(type(value).__name__, value)
```

<a id="faker-mobilenumber"></a>

## `mobileNumber`

`mobileNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def mobileNumber() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.mobileNumber() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.mobileNumber()
print(type(value).__name__, value)
```

<a id="faker-mobileoperator"></a>

## `mobileOperator`

`mobileOperator` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def mobileOperator() -> str
```

Actual signature for `ar_DZ` (Faker 40.69.0):

```text
fake.mobileOperator() -> str
```

Verified availability: 2 locales in Faker 40.69.0. Example locales: `ar_DZ`, `fr_DZ`.

```python
fake = SampleFactory(locale="ar_DZ", seed=7).fake
value = fake.mobileOperator()
print(type(value).__name__, value)
```

<a id="faker-month"></a>

## `month`

`month` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def month() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.month() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.month()
print(type(value).__name__, value)
```

<a id="faker-monthinguj"></a>

## `monthInGuj`

`monthInGuj` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def monthInGuj() -> str
```

Actual signature for `gu_IN` (Faker 40.69.0):

```text
fake.monthInGuj() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `gu_IN`.

```python
fake = SampleFactory(locale="gu_IN", seed=7).fake
value = fake.monthInGuj()
print(type(value).__name__, value)
```

<a id="faker-monthname"></a>

## `monthName`

`monthName` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def monthName() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.monthName() -> str
```

Actual locale variants:

`en_US`, `es_CO`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH` and 81 more:

```text
fake.monthName() -> str
```

`es_ES`, `az_AZ`, `cs_CZ`, `da_DK`, `de`, `de_AT` and 18 more:

```text
fake.monthName()
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.monthName()
print(type(value).__name__, value)
```

<a id="faker-monthnameinguj"></a>

## `monthNameInGuj`

`monthNameInGuj` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def monthNameInGuj() -> str
```

Actual signature for `gu_IN` (Faker 40.69.0):

```text
fake.monthNameInGuj() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `gu_IN`.

```python
fake = SampleFactory(locale="gu_IN", seed=7).fake
value = fake.monthNameInGuj()
print(type(value).__name__, value)
```

<a id="faker-motorcyclelicenseplate"></a>

## `motorcycleLicensePlate`

`motorcycleLicensePlate` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def motorcycleLicensePlate() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.motorcycleLicensePlate() -> str
```

Verified availability: 4 locales in Faker 40.69.0. Example locales: `en_PH`, `es_MX`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.motorcycleLicensePlate()
print(type(value).__name__, value)
```

<a id="faker-motorcyclelicenseplatecdmx"></a>

## `motorcycleLicensePlateCdmx`

`motorcycleLicensePlateCdmx` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def motorcycleLicensePlateCdmx() -> str
```

Actual signature for `es_MX` (Faker 40.69.0):

```text
fake.motorcycleLicensePlateCdmx() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.motorcycleLicensePlateCdmx()
print(type(value).__name__, value)
```

<a id="faker-motorcyclelicenseplatenational"></a>

## `motorcycleLicensePlateNational`

`motorcycleLicensePlateNational` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def motorcycleLicensePlateNational() -> str
```

Actual signature for `es_MX` (Faker 40.69.0):

```text
fake.motorcycleLicensePlateNational() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.motorcycleLicensePlateNational()
print(type(value).__name__, value)
```

<a id="faker-mountainname"></a>

## `mountainName`


Select a localized mountain name as text.

Orionis typed contract:

```text
def mountainName() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.mountainName() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.mountainName()
print(type(value).__name__, value)
```

<a id="faker-msisdn"></a>

## `msisdn`

`msisdn` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def msisdn() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.msisdn() -> str
```

Verified availability: 108 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.msisdn()
print(type(value).__name__, value)
```

<a id="faker-municipality"></a>

## `municipality`

`municipality` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def municipality() -> str
```

Actual signature for `es_CO` (Faker 40.69.0):

```text
fake.municipality() -> str
```

Verified availability: 2 locales in Faker 40.69.0. Example locales: `es_CO`, `es_AR`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.municipality()
print(type(value).__name__, value)
```

<a id="faker-municipalitycode"></a>

## `municipalityCode`

`municipalityCode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def municipalityCode() -> str
```

Actual signature for `es_CO` (Faker 40.69.0):

```text
fake.municipalityCode() -> str
```

Verified availability: 2 locales in Faker 40.69.0. Example locales: `es_CO`, `es_AR`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.municipalityCode()
print(type(value).__name__, value)
```

<a id="faker-name"></a>

## `name`

`name` generates names and identity components for test profiles.

Orionis typed contract:

```text
def name() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.name() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.name()
print(type(value).__name__, value)
```

<a id="faker-namefemale"></a>

## `nameFemale`

`nameFemale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def nameFemale() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.nameFemale() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.nameFemale()
print(type(value).__name__, value)
```

<a id="faker-namemale"></a>

## `nameMale`

`nameMale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def nameMale() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.nameMale() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.nameMale()
print(type(value).__name__, value)
```

<a id="faker-namenonbinary"></a>

## `nameNonbinary`

`nameNonbinary` generates names and identity components for test profiles.

Orionis typed contract:

```text
def nameNonbinary() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.nameNonbinary() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.nameNonbinary()
print(type(value).__name__, value)
```

<a id="faker-nationality"></a>

## `nationality`


Return a localized nationality label, not coordinates or a geographic object.

Orionis typed contract:

```text
def nationality() -> str
```

Actual signature for `pt_PT` (Faker 40.69.0):

```text
fake.nationality() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `pt_PT`.

```python
fake = SampleFactory(locale="pt_PT", seed=7).fake
value = fake.nationality()
print(type(value).__name__, value)
```

<a id="faker-naturalpersonnit"></a>

## `naturalPersonNit`

`naturalPersonNit` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def naturalPersonNit() -> str
```

Actual signature for `es_CO` (Faker 40.69.0):

```text
fake.naturalPersonNit() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `es_CO`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.naturalPersonNit()
print(type(value).__name__, value)
```

<a id="faker-naturalpersonnitwithcheckdigit"></a>

## `naturalPersonNitWithCheckDigit`

`naturalPersonNitWithCheckDigit` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def naturalPersonNitWithCheckDigit() -> str
```

Actual signature for `es_CO` (Faker 40.69.0):

```text
fake.naturalPersonNitWithCheckDigit() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `es_CO`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.naturalPersonNitWithCheckDigit()
print(type(value).__name__, value)
```

<a id="faker-neighborhood"></a>

## `neighborhood`

`neighborhood` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def neighborhood() -> str
```

Actual signature for `pt_BR` (Faker 40.69.0):

```text
fake.neighborhood() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `pt_BR`.

```python
fake = SampleFactory(locale="pt_BR", seed=7).fake
value = fake.neighborhood()
print(type(value).__name__, value)
```

<a id="faker-nichandle"></a>

## `nicHandle`

`nicHandle` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def nicHandle(suffix: str=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.nicHandle(suffix: str = 'FAKE') -> str
```

| Parameter | Purpose |
| --- | --- |
| `suffix` | Generated string suffix. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.nicHandle()
print(type(value).__name__, value)
```

<a id="faker-nichandles"></a>

## `nicHandles`

`nicHandles` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def nicHandles(count: int=..., suffix: str=...) -> list[str]
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.nicHandles(count: int = 1, suffix: str = '????') -> List[str]
```

| Parameter | Purpose |
| --- | --- |
| `count` | Number of items or structures produced by the provider. |
| `suffix` | Generated string suffix. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.nicHandles()
print(type(value).__name__, value)
```

<a id="faker-nie"></a>

## `nie`

`nie` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def nie() -> str
```

Actual signature for `es_ES` (Faker 40.69.0):

```text
fake.nie() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `es_ES`, `es`, `es_CA`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.nie()
print(type(value).__name__, value)
```

<a id="faker-nif"></a>

## `nif`

`nif` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def nif() -> str
```

Actual signature for `es_ES` (Faker 40.69.0):

```text
fake.nif() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `es_ES`, `es`, `es_CA`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.nif()
print(type(value).__name__, value)
```

<a id="faker-nip"></a>

## `nip`


Generate a fictional Polish tax identification number (NIP), including its check digit.

Orionis typed contract:

```text
def nip() -> str
```

Actual signature for `pl_PL` (Faker 40.69.0):

```text
fake.nip() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.nip()
print(type(value).__name__, value)
```

<a id="faker-nonarea2landlineareacode"></a>

## `nonArea2LandlineAreaCode`

`nonArea2LandlineAreaCode` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def nonArea2LandlineAreaCode() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.nonArea2LandlineAreaCode() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.nonArea2LandlineAreaCode()
print(type(value).__name__, value)
```

<a id="faker-nonarea2landlinenumber"></a>

## `nonArea2LandlineNumber`

`nonArea2LandlineNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def nonArea2LandlineNumber() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.nonArea2LandlineNumber() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.nonArea2LandlineNumber()
print(type(value).__name__, value)
```

<a id="faker-nonprofitprefix"></a>

## `nonprofitPrefix`

`nonprofitPrefix` generates company names and expressions for test entities.

Orionis typed contract:

```text
def nonprofitPrefix() -> str
```

Actual signature for `th_TH` (Faker 40.69.0):

```text
fake.nonprofitPrefix() -> str
```

Verified availability: 2 locales in Faker 40.69.0. Example locales: `th`, `th_TH`.

```python
fake = SampleFactory(locale="th_TH", seed=7).fake
value = fake.nonprofitPrefix()
print(type(value).__name__, value)
```

<a id="faker-nuip"></a>

## `nuip`

`nuip` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def nuip() -> str
```

Actual signature for `es_CO` (Faker 40.69.0):

```text
fake.nuip() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `es_CO`.

```python
fake = SampleFactory(locale="es_CO", seed=7).fake
value = fake.nuip()
print(type(value).__name__, value)
```

<a id="faker-nullboolean"></a>

## `nullBoolean`


Return `None`, `True` or `False`, each with the same probability.

Orionis typed contract:

```text
def nullBoolean() -> bool | None
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.nullBoolean() -> bool | None
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.nullBoolean()
print(type(value).__name__, value)
```

<a id="faker-numberedstreet"></a>

## `numberedStreet`

`numberedStreet` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def numberedStreet() -> str
```

Actual signature for `vi_VN` (Faker 40.69.0):

```text
fake.numberedStreet() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.numberedStreet()
print(type(value).__name__, value)
```

<a id="faker-numerify"></a>

## `numerify`


Replace `#` with a digit 0–9, `%` with 1–9, `$` with 2–9, `!` with a digit or empty string and `@` with a nonzero digit or empty string. Other characters remain literal.

Orionis typed contract:

```text
def numerify(text: str=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.numerify(text: str = '###') -> str
```

| Parameter | Purpose |
| --- | --- |
| `text` | Template or text processed by the provider. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.numerify()
print(type(value).__name__, value)
```

<a id="faker-nuss"></a>

## `nuss`

`nuss` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def nuss(company: bool=...) -> str
```

Actual signature for `es_ES` (Faker 40.69.0):

```text
fake.nuss(company: bool = False) -> str
```

| Parameter | Purpose |
| --- | --- |
| `company` | Generates a company NUSS when enabled. |

Verified availability: 3 locales in Faker 40.69.0. Example locales: `es_ES`, `es`, `es_CA`.

```python
fake = SampleFactory(locale="es_ES", seed=7).fake
value = fake.nuss()
print(type(value).__name__, value)
```

<a id="faker-oldpostalcode"></a>

## `oldPostalCode`

`oldPostalCode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def oldPostalCode() -> str
```

Actual signature for `ko_KR` (Faker 40.69.0):

```text
fake.oldPostalCode() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.oldPostalCode()
print(type(value).__name__, value)
```

<a id="faker-opera"></a>

## `opera`

`opera` generates User-Agent strings and components for simulated clients.

Orionis typed contract:

```text
def opera() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.opera() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.opera()
print(type(value).__name__, value)
```

<a id="faker-operatorid"></a>

## `operatorId`

`operatorId` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def operatorId() -> str
```

Actual signature for `ar_JO` (Faker 40.69.0):

```text
fake.operatorId() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `ar_JO`.

```python
fake = SampleFactory(locale="ar_JO", seed=7).fake
value = fake.operatorId()
print(type(value).__name__, value)
```

<a id="faker-ordinalfloornumber"></a>

## `ordinalFloorNumber`

`ordinalFloorNumber` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def ordinalFloorNumber() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.ordinalFloorNumber() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.ordinalFloorNumber()
print(type(value).__name__, value)
```

<a id="faker-ordinalstreetnumber"></a>

## `ordinalStreetNumber`

`ordinalStreetNumber` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def ordinalStreetNumber() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.ordinalStreetNumber() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.ordinalStreetNumber()
print(type(value).__name__, value)
```

<a id="faker-organdvatid"></a>

## `orgAndVatId`

`orgAndVatId` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def orgAndVatId(long: bool=..., dash: bool=...) -> tuple[str, str]
```

Actual signature for `sv_SE` (Faker 40.69.0):

```text
fake.orgAndVatId(long: bool = False, dash: bool = True) -> Tuple[str, str]
```

| Parameter | Purpose |
| --- | --- |
| `long` | Requests the long localized identifier variant. |
| `dash` | Includes a hyphen in the identifier representation. |

Verified availability: 1 locales in Faker 40.69.0. Example locales: `sv_SE`.

```python
fake = SampleFactory(locale="sv_SE", seed=7).fake
value = fake.orgAndVatId()
print(type(value).__name__, value)
```

<a id="faker-orgid"></a>

## `orgId`

`orgId` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def orgId(long: bool=..., dash: bool=...) -> str
```

Actual signature for `sv_SE` (Faker 40.69.0):

```text
fake.orgId(long: bool = False, dash: bool = True) -> str
```

| Parameter | Purpose |
| --- | --- |
| `long` | Requests the long localized identifier variant. |
| `dash` | Includes a hyphen in the identifier representation. |

Verified availability: 1 locales in Faker 40.69.0. Example locales: `sv_SE`.

```python
fake = SampleFactory(locale="sv_SE", seed=7).fake
value = fake.orgId()
print(type(value).__name__, value)
```

<a id="faker-pagibig"></a>

## `pagibig`

`pagibig` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def pagibig() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.pagibig() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.pagibig()
print(type(value).__name__, value)
```

<a id="faker-pan"></a>

## `pan`

`pan` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def pan() -> str
```

Actual signature for `en_IN` (Faker 40.69.0):

```text
fake.pan() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.pan()
print(type(value).__name__, value)
```

<a id="faker-paragraph"></a>

## `paragraph`

`paragraph` generates placeholder text for content and forms.

Orionis typed contract:

```text
def paragraph(nb_sentences: int=..., variable_nb_sentences: bool=..., ext_word_list: Sequence[str] | None=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.paragraph(nb_sentences: int = 3, variable_nb_sentences: bool = True, ext_word_list: Sequence[str] | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `nb_sentences` | Target sentence count. |
| `variable_nb_sentences` | Allows variation around target sentence count. |
| `ext_word_list` | Alternative vocabulary or None for native data. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.paragraph()
print(type(value).__name__, value)
```

<a id="faker-paragraphs"></a>

## `paragraphs`

`paragraphs` generates placeholder text for content and forms.

Orionis typed contract:

```text
def paragraphs(nb: int=..., ext_word_list: Sequence[str] | None=...) -> list[str]
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.paragraphs(nb: int = 3, ext_word_list: Sequence[str] | None = None) -> List[str]
```

| Parameter | Purpose |
| --- | --- |
| `nb` | Requested result count. |
| `ext_word_list` | Alternative vocabulary or None for native data. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.paragraphs()
print(type(value).__name__, value)
```

<a id="faker-parse"></a>

## `parse`

Replaces {{provider}} and {{provider:group}} tokens. Tokens use NATIVE backend names such as first_name; the Python facade method remains camelCase. Unknown tokens raise AttributeError.

Helper accessible through dynamic facade dispatch; not declared in `_ProviderMethods`.

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.parse(text: str) -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
fake.setArguments("small", {"min_value": 1, "max_value": 3})
value = fake.parse("{{first_name}} / {{pyint:small}}")
print(type(value).__name__, value)
```

<a id="faker-partitionedbuildingnumber"></a>

## `partitionedBuildingNumber`

`partitionedBuildingNumber` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def partitionedBuildingNumber() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.partitionedBuildingNumber() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.partitionedBuildingNumber()
print(type(value).__name__, value)
```

<a id="faker-passportdates"></a>

## `passportDates`


Generate formatted birth, issue and expiration dates for a fictional passport; this returns text rather than three date objects.

Orionis typed contract:

```text
def passportDates(birthday: datetime.date=...) -> tuple[str, str, str]
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.passportDates(birthday: datetime.date = datetime.date(2026, 12, 15)) -> Tuple[str, str, str]
```

| Parameter | Purpose |
| --- | --- |
| `birthday` | Reference birth date for the passport. |

Verified availability: 107 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.passportDates()
print(type(value).__name__, value)
```

<a id="faker-passportdob"></a>

## `passportDob`

`passportDob` generates fictional passport formats for fixtures, not valid travel documents.

Orionis typed contract:

```text
def passportDob() -> datetime.date
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.passportDob() -> datetime.date
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.passportDob()
print(type(value).__name__, value)
```

<a id="faker-passportfull"></a>

## `passportFull`


Generate a formatted text block describing a fictional passport, including its owner, number and dates.

Orionis typed contract:

```text
def passportFull() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.passportFull() -> str
```

Verified availability: 107 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.passportFull()
print(type(value).__name__, value)
```

<a id="faker-passportgender"></a>

## `passportGender`

`passportGender` generates fictional passport formats for fixtures, not valid travel documents.

Orionis typed contract:

```text
def passportGender(seed: int=...) -> Literal['M', 'F', 'X']
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.passportGender(seed: int = 0) -> Literal['M', 'F', 'X']
```

| Parameter | Purpose |
| --- | --- |
| `seed` | Provider-specific seed. |

Verified availability: 107 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.passportGender()
print(type(value).__name__, value)
```

<a id="faker-passportnumber"></a>

## `passportNumber`

`passportNumber` generates fictional passport formats for fixtures, not valid travel documents.

Orionis typed contract:

```text
def passportNumber() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.passportNumber() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.passportNumber()
print(type(value).__name__, value)
```

<a id="faker-passportowner"></a>

## `passportOwner`

`passportOwner` generates fictional passport formats for fixtures, not valid travel documents.

Orionis typed contract:

```text
def passportOwner(gender: Literal['M', 'F', 'X']=...) -> tuple[str, str]
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.passportOwner(gender: Literal['M', 'F', 'X'] = 'X') -> Tuple[str, str]
```

Actual locale variants:

`en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE` and 104 more:

```text
fake.passportOwner(gender: Literal['M', 'F', 'X'] = 'X') -> Tuple[str, str]
```

`ru_RU`:

```text
fake.passportOwner(gender: Literal['M', 'F', 'X'] = 'M') -> Tuple[str, str]
```

| Parameter | Purpose |
| --- | --- |
| `gender` | Gender selection using supported locale-specific values. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.passportOwner()
print(type(value).__name__, value)
```

<a id="faker-password"></a>

## `password`

Generates a fictional password with configurable character classes for fixtures; does not compute an authentication hash.

Orionis typed contract:

```text
def password(length: int=..., special_chars: bool=..., digits: bool=..., upper_case: bool=..., lower_case: bool=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.password(length: int = 10, special_chars: bool = True, digits: bool = True, upper_case: bool = True, lower_case: bool = True) -> str
```

| Parameter | Purpose |
| --- | --- |
| `length` | Value length/size; units depend on this provider. |
| `special_chars` | Includes special characters in the fictional password. |
| `digits` | Number of result digits. |
| `upper_case` | Includes uppercase password characters. |
| `lower_case` | Includes lowercase password characters. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.password(length=16)
print(type(value).__name__, value)
```

<a id="faker-pastdate"></a>

## `pastDate`

`pastDate` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def pastDate(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., tzinfo: datetime.tzinfo | None=...) -> datetime.date
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pastDate(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = '-30d', tzinfo: datetime.tzinfo | None = None) -> datetime.date
```

| Parameter | Purpose |
| --- | --- |
| `start_date` | Start boundary: date/time, relative interval or provider-supported format. |
| `tzinfo` | Omit to use the application timezone. An explicit value, including `None`, is passed to the provider. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pastDate(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-pastdatetime"></a>

## `pastDatetime`

`pastDatetime` generates dates, times and intervals for temporal fixtures.

Orionis typed contract:

```text
def pastDatetime(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int=..., tzinfo: datetime.tzinfo | None=...) -> datetime.datetime
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pastDatetime(start_date: datetime.date | datetime.datetime | datetime.timedelta | str | int = '-30d', tzinfo: datetime.tzinfo | None = None) -> datetime.datetime
```

| Parameter | Purpose |
| --- | --- |
| `start_date` | Start boundary: date/time, relative interval or provider-supported format. |
| `tzinfo` | Omit to use the application timezone. An explicit value, including `None`, is passed to the provider. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
from datetime import UTC

fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pastDatetime(tzinfo=UTC)
print(type(value).__name__, value)
```

<a id="faker-personrut"></a>

## `personRut`

`personRut` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def personRut() -> str
```

Actual signature for `es_CL` (Faker 40.69.0):

```text
fake.personRut() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.personRut()
print(type(value).__name__, value)
```

<a id="faker-pesel"></a>

## `pesel`


Generate a fictional Polish PESEL population identifier. Date and gender arguments control its encoded components.

Orionis typed contract:

```text
def pesel(date_of_birth: datetime.datetime | None=..., sex: str | None=...) -> str
```

Actual signature for `pl_PL` (Faker 40.69.0):

```text
fake.pesel(date_of_birth: datetime.datetime | None = None, sex: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `date_of_birth` | Birth date used to build the identifier. |
| `sex` | Sex selection using supported locale-specific values. |

Verified availability: 1 locales in Faker 40.69.0. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.pesel()
print(type(value).__name__, value)
```

<a id="faker-peselcomputecheckdigit"></a>

## `peselComputeCheckDigit`

Calculates a PESEL check digit from the initial digit string; does not generate the whole identifier.

Orionis typed contract:

```text
def peselComputeCheckDigit(pesel: str) -> int
```

Actual signature for `pl_PL` (Faker 40.69.0):

```text
fake.peselComputeCheckDigit(pesel: str) -> int
```

| Parameter | Purpose |
| --- | --- |
| `pesel` | Initial PESEL digits used to compute its check digit. |

Verified availability: 1 locales in Faker 40.69.0. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.peselComputeCheckDigit(pesel="4405140145")
print(type(value).__name__, value)
```

<a id="faker-philhealth"></a>

## `philhealth`

`philhealth` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def philhealth() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.philhealth() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.philhealth()
print(type(value).__name__, value)
```

<a id="faker-phonenumber"></a>

## `phoneNumber`

`phoneNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def phoneNumber() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.phoneNumber() -> str
```

Verified availability: 108 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.phoneNumber()
print(type(value).__name__, value)
```

<a id="faker-phonenumberprefix"></a>

## `phonenumberPrefix`

`phonenumberPrefix` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def phonenumberPrefix() -> int
```

Actual signature for `zh_CN` (Faker 40.69.0):

```text
fake.phonenumberPrefix() -> int
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `zh_CN`.

```python
fake = SampleFactory(locale="zh_CN", seed=7).fake
value = fake.phonenumberPrefix()
print(type(value).__name__, value)
```

<a id="faker-pincodeinarmy"></a>

## `pincodeInArmy`

`pincodeInArmy` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def pincodeInArmy() -> int
```

Actual signature for `en_IN` (Faker 40.69.0):

```text
fake.pincodeInArmy() -> int
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.pincodeInArmy()
print(type(value).__name__, value)
```

<a id="faker-pincodeinmilitary"></a>

## `pincodeInMilitary`

`pincodeInMilitary` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def pincodeInMilitary() -> int
```

Actual signature for `en_IN` (Faker 40.69.0):

```text
fake.pincodeInMilitary() -> int
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.pincodeInMilitary()
print(type(value).__name__, value)
```

<a id="faker-pincodeinstate"></a>

## `pincodeInState`

`pincodeInState` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def pincodeInState(state_abbr: str | None=..., include_union_territories: bool=...) -> int
```

Actual signature for `en_IN` (Faker 40.69.0):

```text
fake.pincodeInState(state_abbr: str | None = None, include_union_territories: bool = False) -> int
```

| Parameter | Purpose |
| --- | --- |
| `state_abbr` | State abbreviation restricting localized output. |
| `include_union_territories` | Includes Indian Union Territories in postal codes. |

Verified availability: 1 locales in Faker 40.69.0. Example locales: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.pincodeInState()
print(type(value).__name__, value)
```

<a id="faker-placename"></a>

## `placeName`

`placeName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def placeName() -> str
```

Actual signature for `pt_PT` (Faker 40.69.0):

```text
fake.placeName() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `pt_PT`.

```python
fake = SampleFactory(locale="pt_PT", seed=7).fake
value = fake.placeName()
print(type(value).__name__, value)
```

<a id="faker-plantname"></a>

## `plantName`


Select a localized plant name as text.

Orionis typed contract:

```text
def plantName() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.plantName() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.plantName()
print(type(value).__name__, value)
```

<a id="faker-plantstreetname"></a>

## `plantStreetName`

`plantStreetName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def plantStreetName() -> str
```

Actual signature for `es_CL` (Faker 40.69.0):

```text
fake.plantStreetName() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.plantStreetName()
print(type(value).__name__, value)
```

<a id="faker-plateletter"></a>

## `plateLetter`

`plateLetter` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def plateLetter() -> str
```

Actual signature for `ru_RU` (Faker 40.69.0):

```text
fake.plateLetter() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.plateLetter()
print(type(value).__name__, value)
```

<a id="faker-plateletterprefix"></a>

## `plateLetterPrefix`

`plateLetterPrefix` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def plateLetterPrefix(region_name: str | None=...) -> str
```

Actual signature for `uk_UA` (Faker 40.69.0):

```text
fake.plateLetterPrefix(region_name: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `region_name` | Region name used to form the local license plate. |

Verified availability: 1 locales in Faker 40.69.0. Example locales: `uk_UA`.

```python
fake = SampleFactory(locale="uk_UA", seed=7).fake
value = fake.plateLetterPrefix()
print(type(value).__name__, value)
```

<a id="faker-platelettersuffix"></a>

## `plateLetterSuffix`

`plateLetterSuffix` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def plateLetterSuffix() -> str
```

Actual signature for `uk_UA` (Faker 40.69.0):

```text
fake.plateLetterSuffix() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `uk_UA`.

```python
fake = SampleFactory(locale="uk_UA", seed=7).fake
value = fake.plateLetterSuffix()
print(type(value).__name__, value)
```

<a id="faker-platenumber"></a>

## `plateNumber`

`plateNumber` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def plateNumber() -> str
```

Actual signature for `ru_RU` (Faker 40.69.0):

```text
fake.plateNumber() -> str
```

Verified availability: 2 locales in Faker 40.69.0. Example locales: `ru_RU`, `uk_UA`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.plateNumber()
print(type(value).__name__, value)
```

<a id="faker-platenumberextra"></a>

## `plateNumberExtra`

`plateNumberExtra` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def plateNumberExtra() -> str
```

Actual signature for `ru_RU` (Faker 40.69.0):

```text
fake.plateNumberExtra() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.plateNumberExtra()
print(type(value).__name__, value)
```

<a id="faker-platenumberspecial"></a>

## `plateNumberSpecial`

`plateNumberSpecial` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def plateNumberSpecial() -> str
```

Actual signature for `ru_RU` (Faker 40.69.0):

```text
fake.plateNumberSpecial() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.plateNumberSpecial()
print(type(value).__name__, value)
```

<a id="faker-plateregioncode"></a>

## `plateRegionCode`

`plateRegionCode` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def plateRegionCode(region_name: str | None=...) -> str
```

Actual signature for `uk_UA` (Faker 40.69.0):

```text
fake.plateRegionCode(region_name: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `region_name` | Region name used to form the local license plate. |

Verified availability: 1 locales in Faker 40.69.0. Example locales: `uk_UA`.

```python
fake = SampleFactory(locale="uk_UA", seed=7).fake
value = fake.plateRegionCode()
print(type(value).__name__, value)
```

<a id="faker-platesuffix"></a>

## `plateSuffix`

`plateSuffix` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def plateSuffix() -> str
```

Actual signature for `ru_RU` (Faker 40.69.0):

```text
fake.plateSuffix() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `ru_RU`.

```python
fake = SampleFactory(locale="ru_RU", seed=7).fake
value = fake.plateSuffix()
print(type(value).__name__, value)
```

<a id="faker-pldtarea2landlinenumber"></a>

## `pldtArea2LandlineNumber`

`pldtArea2LandlineNumber` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def pldtArea2LandlineNumber() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.pldtArea2LandlineNumber() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.pldtArea2LandlineNumber()
print(type(value).__name__, value)
```

<a id="faker-policeid"></a>

## `policeId`

`policeId` generates fictional administrative or tax identifiers; format depends on country.

Orionis typed contract:

```text
def policeId() -> str
```

Actual signature for `el_GR` (Faker 40.69.0):

```text
fake.policeId() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `el_GR`.

```python
fake = SampleFactory(locale="el_GR", seed=7).fake
value = fake.policeId()
print(type(value).__name__, value)
```

<a id="faker-portnumber"></a>

## `portNumber`

`portNumber` generates Internet addresses and formats for test data; generating a string does not open a connection.

Orionis typed contract:

```text
def portNumber(is_system: bool=..., is_user: bool=..., is_dynamic: bool=...) -> int
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.portNumber(is_system: bool = False, is_user: bool = False, is_dynamic: bool = False) -> int
```

| Parameter | Purpose |
| --- | --- |
| `is_system` | Selects system or well-known ports. |
| `is_user` | Selects user or registered ports. |
| `is_dynamic` | Selects dynamic/private/ephemeral ports. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.portNumber()
print(type(value).__name__, value)
```

<a id="faker-postal-code"></a>

## `postalCode`

`postalCode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def postalCode() -> str
```

Actual signature for `ko_KR` (Faker 40.69.0):

```text
fake.postalCode() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `ko_KR`.

```python
fake = SampleFactory(locale="ko_KR", seed=7).fake
value = fake.postalCode()
print(type(value).__name__, value)
```

<a id="faker-postalcodeletter"></a>

## `postalCodeLetter`

`postalCodeLetter` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def postalCodeLetter() -> str
```

Actual signature for `en_CA` (Faker 40.69.0):

```text
fake.postalCodeLetter() -> str
```

Verified availability: 2 locales in Faker 40.69.0. Example locales: `en_CA`, `fr_CA`.

```python
fake = SampleFactory(locale="en_CA", seed=7).fake
value = fake.postalCodeLetter()
print(type(value).__name__, value)
```

<a id="faker-postalcode"></a>

## `postalcode`

`postalcode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def postalcode() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.postalcode() -> str
```

Verified availability: 50 locales in Faker 40.69.0. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.postalcode()
print(type(value).__name__, value)
```

<a id="faker-postalcodeinprovince"></a>

## `postalcodeInProvince`

`postalcodeInProvince` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def postalcodeInProvince(province_abbr: str | None=...) -> str
```

Actual signature for `en_CA` (Faker 40.69.0):

```text
fake.postalcodeInProvince(province_abbr: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `province_abbr` | Locale-supported province abbreviation. |

Verified availability: 2 locales in Faker 40.69.0. Example locales: `en_CA`, `fr_CA`.

```python
fake = SampleFactory(locale="en_CA", seed=7).fake
value = fake.postalcodeInProvince()
print(type(value).__name__, value)
```

<a id="faker-postalcodeinstate"></a>

## `postalcodeInState`

`postalcodeInState` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def postalcodeInState(state_abbr: str | None=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.postalcodeInState(state_abbr: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `state_abbr` | State abbreviation restricting localized output. |

Verified availability: 46 locales in Faker 40.69.0. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.postalcodeInState()
print(type(value).__name__, value)
```

<a id="faker-postalcodeplus4"></a>

## `postalcodePlus4`

`postalcodePlus4` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def postalcodePlus4() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.postalcodePlus4() -> str
```

Verified availability: 46 locales in Faker 40.69.0. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.postalcodePlus4()
print(type(value).__name__, value)
```

<a id="faker-postcode"></a>

## `postcode`

`postcode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def postcode() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.postcode() -> str
```

Actual locale variants:

`en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE` and 104 more:

```text
fake.postcode() -> str
```

`pt_BR`:

```text
fake.postcode(formatted: bool = True) -> str
```

| Parameter | Purpose |
| --- | --- |
| `formatted` | Controls postal-code presentation in supporting locales. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.postcode()
print(type(value).__name__, value)
```

<a id="faker-postcodecityprovince"></a>

## `postcodeCityProvince`

`postcodeCityProvince` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def postcodeCityProvince() -> str
```

Actual signature for `it_IT` (Faker 40.69.0):

```text
fake.postcodeCityProvince() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `it_IT`.

```python
fake = SampleFactory(locale="it_IT", seed=7).fake
value = fake.postcodeCityProvince()
print(type(value).__name__, value)
```

<a id="faker-postcodeinarmy"></a>

## `postcodeInArmy`

`postcodeInArmy` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def postcodeInArmy() -> int
```

Actual signature for `en_IN` (Faker 40.69.0):

```text
fake.postcodeInArmy() -> int
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.postcodeInArmy()
print(type(value).__name__, value)
```

<a id="faker-postcodeinmilitary"></a>

## `postcodeInMilitary`

`postcodeInMilitary` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def postcodeInMilitary() -> int
```

Actual signature for `en_IN` (Faker 40.69.0):

```text
fake.postcodeInMilitary() -> int
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `en_IN`.

```python
fake = SampleFactory(locale="en_IN", seed=7).fake
value = fake.postcodeInMilitary()
print(type(value).__name__, value)
```

<a id="faker-postcodeinprovince"></a>

## `postcodeInProvince`

`postcodeInProvince` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def postcodeInProvince(province_abbr: str | None=...) -> str
```

Actual signature for `en_CA` (Faker 40.69.0):

```text
fake.postcodeInProvince(province_abbr: str | None = None) -> str
```

| Parameter | Purpose |
| --- | --- |
| `province_abbr` | Locale-supported province abbreviation. |

Verified availability: 2 locales in Faker 40.69.0. Example locales: `en_CA`, `fr_CA`.

```python
fake = SampleFactory(locale="en_CA", seed=7).fake
value = fake.postcodeInProvince()
print(type(value).__name__, value)
```

<a id="faker-postcodeinstate"></a>

## `postcodeInState`

`postcodeInState` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def postcodeInState(state_abbr: str | None=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.postcodeInState(state_abbr: str | None = None) -> str
```

Actual locale variants:

`en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG` and 43 more:

```text
fake.postcodeInState(state_abbr: str | None = None) -> str
```

`en_IN`:

```text
fake.postcodeInState(state_abbr: str | None = None, include_union_territories: bool = False) -> int
```

| Parameter | Purpose |
| --- | --- |
| `state_abbr` | State abbreviation restricting localized output. |
| `include_union_territories` | Includes Indian Union Territories in postal codes. |

Verified availability: 50 locales in Faker 40.69.0. Example locales: `en_US`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_EG`, `ar_JO`, `ar_PS`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.postcodeInState()
print(type(value).__name__, value)
```

<a id="faker-prefecture"></a>

## `prefecture`

`prefecture` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def prefecture() -> str
```

Actual signature for `ja_JP` (Faker 40.69.0):

```text
fake.prefecture() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `ja_JP`.

```python
fake = SampleFactory(locale="ja_JP", seed=7).fake
value = fake.prefecture()
print(type(value).__name__, value)
```

<a id="faker-prefix"></a>

## `prefix`

`prefix` generates names and identity components for test profiles.

Orionis typed contract:

```text
def prefix() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.prefix() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.prefix()
print(type(value).__name__, value)
```

<a id="faker-prefixfemale"></a>

## `prefixFemale`

`prefixFemale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def prefixFemale() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.prefixFemale() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.prefixFemale()
print(type(value).__name__, value)
```

<a id="faker-prefixmale"></a>

## `prefixMale`

`prefixMale` generates names and identity components for test profiles.

Orionis typed contract:

```text
def prefixMale() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.prefixMale() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.prefixMale()
print(type(value).__name__, value)
```

<a id="faker-prefixnonbinary"></a>

## `prefixNonbinary`

`prefixNonbinary` generates names and identity components for test profiles.

Orionis typed contract:

```text
def prefixNonbinary() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.prefixNonbinary() -> str
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.prefixNonbinary()
print(type(value).__name__, value)
```

<a id="faker-pricetag"></a>

## `pricetag`


Generate a formatted price label containing localized currency notation. The result is text, not a numeric amount or currency code.

Orionis typed contract:

```text
def pricetag() -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pricetag() -> str
```

Actual locale variants:

`en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE` and 96 more:

```text
fake.pricetag() -> str
```

`az_AZ`, `da_DK`, `de`, `de_CH`, `de_DE`, `en_CA` and 3 more:

```text
fake.pricetag()
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pricetag()
print(type(value).__name__, value)
```

<a id="faker-profile"></a>

## `profile`


Generate a dictionary of composite profile fields, including person, contact and location data. `fields` selects keys; values may include dates and numeric objects that need explicit JSON conversion.

Orionis typed contract:

```text
def profile(fields: list[str] | None=..., sex: Literal['M', 'F', 'X'] | None=...) -> dict[str, str | tuple[Decimal, Decimal] | list[str] | datetime.date]
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.profile(fields: List[str] | None = None, sex: Literal['M', 'F', 'X'] | None = None) -> Dict[str, str | Tuple[decimal.Decimal, decimal.Decimal] | List[str] | datetime.date]
```

| Parameter | Purpose |
| --- | --- |
| `fields` | Profile field names included in the result. |
| `sex` | Sex selection using supported locale-specific values. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.profile()
print(type(value).__name__, value)
```

<a id="faker-protocollicenseplate"></a>

## `protocolLicensePlate`

`protocolLicensePlate` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def protocolLicensePlate() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.protocolLicensePlate() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.protocolLicensePlate()
print(type(value).__name__, value)
```

<a id="faker-provider"></a>

## `provider`

Looks up a provider by its case-insensitive __provider__ identifier, or returns None. Receiving a native object neither registers it nor adds methods.

Helper accessible through dynamic facade dispatch; not declared in `_ProviderMethods`.

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.provider(name: str) -> ForwardRef('BaseProvider') | None
```

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.provider("person")
print(type(value).__name__, value)
```

<a id="faker-providercode"></a>

## `providerCode`

`providerCode` generates fictional telephone numbers in local formats.

Orionis typed contract:

```text
def providerCode() -> str
```

Actual signature for `ar_PS` (Faker 40.69.0):

```text
fake.providerCode() -> str
```

Verified availability: 2 locales in Faker 40.69.0. Example locales: `ar_PS`, `az_AZ`.

```python
fake = SampleFactory(locale="ar_PS", seed=7).fake
value = fake.providerCode()
print(type(value).__name__, value)
```

<a id="faker-province"></a>

## `province`

`province` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def province() -> str
```

Actual signature for `en_CA` (Faker 40.69.0):

```text
fake.province() -> str
```

Actual locale variants:

`en_CA`, `en_PH`, `es_AR`, `es_CL`, `fil_PH`, `fr_CA` and 9 more:

```text
fake.province() -> str
```

`vi_VN`:

```text
fake.province()
```

Verified availability: 16 locales in Faker 40.69.0. Example locales: `en_CA`, `en_PH`, `es_AR`, `es_CL`, `fil_PH`, `fr_CA`, `ko_KR`, `ne_NP`.

```python
fake = SampleFactory(locale="en_CA", seed=7).fake
value = fake.province()
print(type(value).__name__, value)
```

<a id="faker-provinceabbr"></a>

## `provinceAbbr`

`provinceAbbr` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def provinceAbbr() -> str
```

Actual signature for `en_CA` (Faker 40.69.0):

```text
fake.provinceAbbr() -> str
```

Verified availability: 2 locales in Faker 40.69.0. Example locales: `en_CA`, `fr_CA`.

```python
fake = SampleFactory(locale="en_CA", seed=7).fake
value = fake.provinceAbbr()
print(type(value).__name__, value)
```

<a id="faker-provincecode"></a>

## `provinceCode`

`provinceCode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def provinceCode() -> str
```

Actual signature for `es_CL` (Faker 40.69.0):

```text
fake.provinceCode() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `es_CL`.

```python
fake = SampleFactory(locale="es_CL", seed=7).fake
value = fake.provinceCode()
print(type(value).__name__, value)
```

<a id="faker-provincelgu"></a>

## `provinceLgu`

`provinceLgu` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def provinceLgu() -> str
```

Actual signature for `en_PH` (Faker 40.69.0):

```text
fake.provinceLgu() -> str
```

Verified availability: 3 locales in Faker 40.69.0. Example locales: `en_PH`, `fil_PH`, `tl_PH`.

```python
fake = SampleFactory(locale="en_PH", seed=7).fake
value = fake.provinceLgu()
print(type(value).__name__, value)
```

<a id="faker-provincename"></a>

## `provinceName`

`provinceName` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def provinceName() -> str
```

Actual signature for `vi_VN` (Faker 40.69.0):

```text
fake.provinceName() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.provinceName()
print(type(value).__name__, value)
```

<a id="faker-provinceprefix"></a>

## `provincePrefix`

`provincePrefix` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def provincePrefix() -> str
```

Actual signature for `vi_VN` (Faker 40.69.0):

```text
fake.provincePrefix() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `vi_VN`.

```python
fake = SampleFactory(locale="vi_VN", seed=7).fake
value = fake.provincePrefix()
print(type(value).__name__, value)
```

<a id="faker-provincescode"></a>

## `provincesCode`

`provincesCode` generates addresses and geographic subdivisions for test forms, deliveries and profiles.

Orionis typed contract:

```text
def provincesCode() -> str
```

Actual signature for `es_AR` (Faker 40.69.0):

```text
fake.provincesCode() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `es_AR`.

```python
fake = SampleFactory(locale="es_AR", seed=7).fake
value = fake.provincesCode()
print(type(value).__name__, value)
```

<a id="faker-psv"></a>

## `psv`


Generate text rows separated by pipes (`|`), with optional headers and provider-based column formats. This returns text without writing a file.

Orionis typed contract:

```text
def psv(header: Sequence[str] | None=..., data_columns: tuple[str, str]=..., num_rows: int=..., include_row_ids: bool=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.psv(header: Sequence[str] | None = None, data_columns: Tuple[str, str] = ('{{name}}', '{{address}}'), num_rows: int = 10, include_row_ids: bool = False) -> str
```

| Parameter | Purpose |
| --- | --- |
| `header` | Column headings or None to omit them. |
| `data_columns` | Structure, column or generator-token definition. |
| `num_rows` | Number of serialized data rows. |
| `include_row_ids` | Adds a sequential row identifier. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.psv(num_rows=2)
print(type(value).__name__, value)
```

<a id="faker-publictransportlicenseplate"></a>

## `publicTransportLicensePlate`

`publicTransportLicensePlate` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def publicTransportLicensePlate() -> str
```

Actual signature for `es_MX` (Faker 40.69.0):

```text
fake.publicTransportLicensePlate() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.publicTransportLicensePlate()
print(type(value).__name__, value)
```

<a id="faker-publictransportlicenseplatelettered"></a>

## `publicTransportLicensePlateLettered`

`publicTransportLicensePlateLettered` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def publicTransportLicensePlateLettered() -> str
```

Actual signature for `es_MX` (Faker 40.69.0):

```text
fake.publicTransportLicensePlateLettered() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.publicTransportLicensePlateLettered()
print(type(value).__name__, value)
```

<a id="faker-publictransportlicenseplatenumbered"></a>

## `publicTransportLicensePlateNumbered`

`publicTransportLicensePlateNumbered` generates vehicle plates and identifiers for examples and fixtures.

Orionis typed contract:

```text
def publicTransportLicensePlateNumbered() -> str
```

Actual signature for `es_MX` (Faker 40.69.0):

```text
fake.publicTransportLicensePlateNumbered() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `es_MX`.

```python
fake = SampleFactory(locale="es_MX", seed=7).fake
value = fake.publicTransportLicensePlateNumbered()
print(type(value).__name__, value)
```

<a id="faker-pwzdoctor"></a>

## `pwzDoctor`

`pwzDoctor` generates names and identity components for test profiles.

Orionis typed contract:

```text
def pwzDoctor() -> str
```

Actual signature for `pl_PL` (Faker 40.69.0):

```text
fake.pwzDoctor() -> str
```

Verified availability: 1 locales in Faker 40.69.0. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.pwzDoctor()
print(type(value).__name__, value)
```

<a id="faker-pwzdoctorcomputecheckdigit"></a>

## `pwzDoctorComputeCheckDigit`

Calculates the Polish doctor identifier check digit from its digit sequence.

Orionis typed contract:

```text
def pwzDoctorComputeCheckDigit(x: Sequence[int]) -> int
```

Actual signature for `pl_PL` (Faker 40.69.0):

```text
fake.pwzDoctorComputeCheckDigit(x: Sequence[int]) -> int
```

| Parameter | Purpose |
| --- | --- |
| `x` | Digit sequence used for check-digit calculation. |

Verified availability: 1 locales in Faker 40.69.0. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.pwzDoctorComputeCheckDigit(x=[1, 2, 3, 4, 5, 6])
print(type(value).__name__, value)
```

<a id="faker-pwznurse"></a>

## `pwzNurse`

`pwzNurse` generates names and identity components for test profiles.

Orionis typed contract:

```text
def pwzNurse(kind: str=...) -> str
```

Actual signature for `pl_PL` (Faker 40.69.0):

```text
fake.pwzNurse(kind: str = 'nurse') -> str
```

| Parameter | Purpose |
| --- | --- |
| `kind` | Nursing profession kind for a PWZ identifier; defaults to nurse. |

Verified availability: 1 locales in Faker 40.69.0. Example locales: `pl_PL`.

```python
fake = SampleFactory(locale="pl_PL", seed=7).fake
value = fake.pwzNurse()
print(type(value).__name__, value)
```

<a id="faker-pybool"></a>

## `pybool`

Boolean with `truth_probability` between 0 and 100.

Orionis typed contract:

```text
def pybool(truth_probability: int=...) -> bool
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pybool(truth_probability: int = 50) -> bool
```

| Parameter | Purpose |
| --- | --- |
| `truth_probability` | True percentage (0 to 100). |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pybool()
print(type(value).__name__, value)
```

<a id="faker-pydecimal"></a>

## `pydecimal`


Generate a `decimal.Decimal` with configured integer/fractional digits, sign and optional bounds. The result stays a Decimal; it is neither a formatted price label nor a float.

Orionis typed contract:

```text
def pydecimal(left_digits: int | None=..., right_digits: int | None=..., positive: bool | None=..., min_value: float | int | Decimal | None=..., max_value: float | int | Decimal | None=...) -> Decimal
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pydecimal(left_digits: int | None = None, right_digits: int | None = None, positive: bool | None = None, min_value: float | int | decimal.Decimal | None = None, max_value: float | int | decimal.Decimal | None = None) -> decimal.Decimal
```

| Parameter | Purpose |
| --- | --- |
| `left_digits` | Digit count to the left of the decimal separator. |
| `right_digits` | Fractional digit count. |
| `positive` | Restricts sign when not None. |
| `min_value` | Minimum permitted numeric value. |
| `max_value` | Maximum permitted numeric value. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pydecimal(left_digits=3, right_digits=2, positive=True)
print(type(value).__name__, value)
```

<a id="faker-pydict"></a>

## `pydict`


Generate a dictionary whose values use the permitted Python types/providers. `variable_nb_elements` varies the requested count; resulting values can need explicit JSON conversion.

Orionis typed contract:

```text
def pydict(nb_elements: int=..., variable_nb_elements: bool=..., value_types: list[type] | tuple[type, ...] | None=..., allowed_types: list[type] | tuple[type, ...] | None=...) -> dict[Any, Any]
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pydict(nb_elements: int = 10, variable_nb_elements: bool = True, value_types: List[Type] | Tuple[Type, ...] | None = None, allowed_types: List[Type] | Tuple[Type, ...] | None = None) -> Dict[Any, Any]
```

| Parameter | Purpose |
| --- | --- |
| `nb_elements` | Number of elements to generate. |
| `variable_nb_elements` | Allows count variation around its target. |
| `value_types` | Python types of generated values. |
| `allowed_types` | Python types the container may select. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pydict()
print(type(value).__name__, value)
```

<a id="faker-pyfloat"></a>

## `pyfloat`


Generate a Python float with digit/sign/range controls. Binary floating-point does not guarantee exact decimal monetary arithmetic; use `pydecimal` when the fixture requires Decimal.

Orionis typed contract:

```text
def pyfloat(left_digits: int | None=..., right_digits: int | None=..., positive: bool | None=..., min_value: float | int | None=..., max_value: float | int | None=...) -> float
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pyfloat(left_digits: int | None = None, right_digits: int | None = None, positive: bool | None = None, min_value: float | int | None = None, max_value: float | int | None = None) -> float
```

| Parameter | Purpose |
| --- | --- |
| `left_digits` | Digit count to the left of the decimal separator. |
| `right_digits` | Fractional digit count. |
| `positive` | Restricts sign when not None. |
| `min_value` | Minimum permitted numeric value. |
| `max_value` | Maximum permitted numeric value. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pyfloat(left_digits=2, right_digits=2, positive=True)
print(type(value).__name__, value)
```

<a id="faker-pyint"></a>

## `pyint`


Generate an integer using `min_value`, `max_value` and `step`. These argument names differ from `randomInt`'s `min`/`max`.

Orionis typed contract:

```text
def pyint(min_value: int=..., max_value: int=..., step: int=...) -> int
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pyint(min_value: int = 0, max_value: int = 9999, step: int = 1) -> int
```

| Parameter | Purpose |
| --- | --- |
| `min_value` | Minimum permitted numeric value. |
| `max_value` | Maximum permitted numeric value. |
| `step` | Integer selection step. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pyint()
print(type(value).__name__, value)
```

<a id="faker-pyiterable"></a>

## `pyiterable`


Choose a generated list, tuple or set. The return container itself varies, so inspect its type rather than assuming a list or a lazy generator.

Orionis typed contract:

```text
def pyiterable(nb_elements: int=..., variable_nb_elements: bool=..., value_types: list[type] | tuple[type, ...] | None=..., allowed_types: list[type] | tuple[type, ...] | None=...) -> Iterable[Any]
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pyiterable(nb_elements: int = 10, variable_nb_elements: bool = True, value_types: List[Type] | Tuple[Type, ...] | None = None, allowed_types: List[Type] | Tuple[Type, ...] | None = None) -> Iterable[Any]
```

| Parameter | Purpose |
| --- | --- |
| `nb_elements` | Number of elements to generate. |
| `variable_nb_elements` | Allows count variation around its target. |
| `value_types` | Python types of generated values. |
| `allowed_types` | Python types the container may select. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pyiterable()
print(type(value).__name__, value)
```

<a id="faker-pylist"></a>

## `pylist`


Generate a list with configurable value types and element count. Disable `variable_nb_elements` when the requested count must stay fixed.

Orionis typed contract:

```text
def pylist(nb_elements: int=..., variable_nb_elements: bool=..., value_types: list[type] | tuple[type, ...] | None=..., allowed_types: list[type] | tuple[type, ...] | None=...) -> list[Any]
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pylist(nb_elements: int = 10, variable_nb_elements: bool = True, value_types: List[Type] | Tuple[Type, ...] | None = None, allowed_types: List[Type] | Tuple[Type, ...] | None = None) -> List[Any]
```

| Parameter | Purpose |
| --- | --- |
| `nb_elements` | Number of elements to generate. |
| `variable_nb_elements` | Allows count variation around its target. |
| `value_types` | Python types of generated values. |
| `allowed_types` | Python types the container may select. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pylist()
print(type(value).__name__, value)
```

<a id="faker-pyobject"></a>

## `pyobject`


Generate an object of the requested supported Python type, or choose one when `object_type=None`. Inspect the result; it can be a scalar, container or None.

Orionis typed contract:

```text
def pyobject(object_type: type[bool | str | float | int | tuple | set | list | Iterable | dict] | None=...) -> bool | str | float | int | tuple | set | list | Iterable | dict | None
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pyobject(object_type: Type[bool | str | float | int | tuple | set | list | Iterable | dict] | None = None) -> bool | str | float | int | tuple | set | list | Iterable | dict | None
```

| Parameter | Purpose |
| --- | --- |
| `object_type` | Python type of the generated object. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pyobject()
print(type(value).__name__, value)
```

<a id="faker-pyset"></a>

## `pyset`


Generate a set, which removes duplicate generated values and has no defined iteration order. Its final size can be smaller than the number of sampled values.

Orionis typed contract:

```text
def pyset(nb_elements: int=..., variable_nb_elements: bool=..., value_types: list[type] | tuple[type, ...] | None=..., allowed_types: list[type] | tuple[type, ...] | None=...) -> set[Any]
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pyset(nb_elements: int = 10, variable_nb_elements: bool = True, value_types: List[Type] | Tuple[Type, ...] | None = None, allowed_types: List[Type] | Tuple[Type, ...] | None = None) -> Set[Any]
```

| Parameter | Purpose |
| --- | --- |
| `nb_elements` | Number of elements to generate. |
| `variable_nb_elements` | Allows count variation around its target. |
| `value_types` | Python types of generated values. |
| `allowed_types` | Python types the container may select. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pyset()
print(type(value).__name__, value)
```

<a id="faker-pystr"></a>

## `pystr`

`pystr` generates Python values and containers for test attributes.

Orionis typed contract:

```text
def pystr(min_chars: int | None=..., max_chars: int=..., prefix: str=..., suffix: str=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pystr(min_chars: int | None = None, max_chars: int = 20, prefix: str = '', suffix: str = '') -> str
```

| Parameter | Purpose |
| --- | --- |
| `min_chars` | Minimum string length. |
| `max_chars` | Maximum string length. |
| `prefix` | Generated string prefix. |
| `suffix` | Generated string suffix. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pystr(min_chars=6, max_chars=12)
print(type(value).__name__, value)
```

<a id="faker-pystrformat"></a>

## `pystrFormat`


Expand `?`/numeric placeholders and native `{{provider}}` tokens in a string template. Token names such as `random_int` remain native snake_case even though the facade call is camelCase.

Orionis typed contract:

```text
def pystrFormat(string_format: str=..., letters: str=...) -> str
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pystrFormat(string_format: str = '?#-###{{random_int}}{{random_letter}}', letters: str = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ') -> str
```

| Parameter | Purpose |
| --- | --- |
| `string_format` | Template with tokens for formatted text generation. |
| `letters` | Alphabetic character population. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pystrFormat()
print(type(value).__name__, value)
```

<a id="faker-pystruct"></a>

## `pystruct`


Return a three-element tuple containing a generated list and two dictionaries. `count` controls the generated structures; this is not one flat dictionary.

Orionis typed contract:

```text
def pystruct(count: int=..., value_types: list[type] | tuple[type, ...] | None=..., allowed_types: list[type] | tuple[type, ...] | None=...) -> tuple[list, dict, dict]
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pystruct(count: int = 10, value_types: List[Type] | Tuple[Type, ...] | None = None, allowed_types: List[Type] | Tuple[Type, ...] | None = None) -> Tuple[List, Dict, Dict]
```

| Parameter | Purpose |
| --- | --- |
| `count` | Number of items or structures produced by the provider. |
| `value_types` | Python types of generated values. |
| `allowed_types` | Python types the container may select. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pystruct()
print(type(value).__name__, value)
```

<a id="faker-pytimezone"></a>

## `pytimezone`


Generate a timezone object implementing `datetime.tzinfo` from the backend's timezone provider. This neither returns a date nor changes `app.timezone`; forwarded arguments belong to that provider.

Orionis typed contract:

```text
def pytimezone(*args: Any, **kwargs: Any) -> datetime.tzinfo | None
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pytimezone(*args: Any, **kwargs: Any) -> datetime.tzinfo | None
```

| Parameter | Purpose |
| --- | --- |
| `args` | Positional arguments for generated Python types. |
| `kwargs` | Keyword arguments for generated Python types. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pytimezone()
print(type(value).__name__, value)
```

<a id="faker-pytuple"></a>

## `pytuple`


Generate a tuple with configurable value types and element count. This is an immutable container, but its nested values may be mutable.

Orionis typed contract:

```text
def pytuple(nb_elements: int=..., variable_nb_elements: bool=..., value_types: list[type] | tuple[type, ...] | None=..., allowed_types: list[type] | tuple[type, ...] | None=...) -> tuple[Any, ...]
```

Actual signature for `en_US` (Faker 40.69.0):

```text
fake.pytuple(nb_elements: int = 10, variable_nb_elements: bool = True, value_types: List[Type] | Tuple[Type, ...] | None = None, allowed_types: List[Type] | Tuple[Type, ...] | None = None) -> Tuple[Any, ...]
```

| Parameter | Purpose |
| --- | --- |
| `nb_elements` | Number of elements to generate. |
| `variable_nb_elements` | Allows count variation around its target. |
| `value_types` | Python types of generated values. |
| `allowed_types` | Python types the container may select. |

Verified availability: 111 locales in Faker 40.69.0. Example locales: `en_US`, `es_CO`, `es_ES`, `am_ET`, `ar_AA`, `ar_AE`, `ar_BH`, `ar_DZ`.

```python
fake = SampleFactory(locale="en_US", seed=7).fake
value = fake.pytuple()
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
